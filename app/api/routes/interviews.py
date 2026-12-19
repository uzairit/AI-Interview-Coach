from datetime import datetime
from difflib import SequenceMatcher
import logging
import re

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import require_session
from app.db.session import SessionLocal
from app.models.candidate import Candidate
from app.models.interview import Interview
from app.models.message import InterviewMessage
from app.models.report import EvaluationReport
from app.models.resume import Resume
from app.models.video_session import VideoSession
from app.schemas.interview import AnswerSubmit, InterviewCreate
from app.services.beyond_presence_service import BeyondPresenceError, BeyondPresenceService
from app.services.evaluation_service import evaluate_answers
from app.services.groq_client import GroqError
from app.services.interview_engine import start_interview, submit_answer
from app.services.question_generator import fallback_questions, generate_questions

router = APIRouter(prefix="/interviews", tags=["interviews"])
logger = logging.getLogger(__name__)


def db_candidate(db: Session, token: str) -> Candidate:
    candidate = db.query(Candidate).filter(Candidate.session_token == token).first()
    if not candidate:
        raise HTTPException(status_code=404, detail={"code": "SESSION_NOT_FOUND", "message": "Candidate session not found."})
    return candidate


def owned_interview(db: Session, interview_id: str, candidate: Candidate) -> Interview:
    interview = db.query(Interview).filter(Interview.id == interview_id, Interview.candidate_id == candidate.id).first()
    if not interview:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Interview not found."})
    return interview


@router.get("/history")
def interview_history(token: str = Depends(require_session)):
    db = SessionLocal()
    candidate = db_candidate(db, token)
    interviews = db.query(Interview).filter(
        Interview.candidate_id == candidate.id
    ).order_by(Interview.started_at.desc()).all()
    items = []
    for interview in interviews:
        report = db.query(EvaluationReport).filter(
            EvaluationReport.interview_id == interview.id
        ).first()
        plan = interview.question_plan or []
        items.append({
            "interview_id": interview.id,
            "target_role": candidate.target_role,
            "mode": interview.mode,
            "status": interview.status,
            "completion_status": report.completion_status if report else None,
            "overall_score": report.overall_score if report else None,
            "question_count": len(plan),
            "answered_count": interview.current_question_index,
            "started_at": interview.started_at.isoformat() if interview.started_at else None,
            "has_report": report is not None,
        })
    db.close()
    return {"items": items}


@router.get("/video-configuration")
def video_configuration(token: str = Depends(require_session)):
    db = SessionLocal()
    db_candidate(db, token)
    db.close()
    provider = BeyondPresenceService()
    return {
        "available": provider.available,
        "missing_configuration": provider.missing_configuration,
    }


@router.post("")
def create_interview(payload: InterviewCreate, token: str = Depends(require_session)):
    if payload.mode == "video":
        provider = BeyondPresenceService()
        if not provider.available:
            missing = ", ".join(provider.missing_configuration)
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "VIDEO_NOT_CONFIGURED",
                    "message": f"Configure {missing} before starting a Beyond Presence interview.",
                },
            )

    db = SessionLocal()
    candidate = db_candidate(db, token)
    resume = db.query(Resume).filter(Resume.id == payload.resume_id, Resume.candidate_id == candidate.id).first()
    if not resume:
        db.close()
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Resume not found."})
    if resume.processing_status != "confirmed":
        db.close()
        raise HTTPException(status_code=409, detail={"code": "PROFILE_NOT_CONFIRMED", "message": "Confirm the extracted resume profile first."})

    try:
        questions, usage = generate_questions(candidate.target_role, resume.parsed_profile or {}, settings.max_interview_questions)
    except GroqError:
        questions = fallback_questions(candidate.target_role, resume.parsed_profile or {})

    interview = Interview(
        candidate_id=candidate.id,
        resume_id=resume.id,
        mode=payload.mode,
        question_plan=questions,
        status="created",
        current_question_index=0,
    )
    db.add(interview)
    db.commit()
    db.refresh(interview)
    start_interview(db, interview)
    result = {
        "interview_id": interview.id,
        "status": interview.status,
        "mode": interview.mode,
        "current_question_index": 0,
        "question_count": len(questions),
        "current_question": questions[0]["question"] if questions else None,
    }
    db.close()
    return result


@router.get("/{interview_id}")
def get_interview(interview_id: str, token: str = Depends(require_session)):
    db = SessionLocal()
    candidate = db_candidate(db, token)
    interview = owned_interview(db, interview_id, candidate)
    plan = interview.question_plan or []
    index = interview.current_question_index
    messages = db.query(InterviewMessage).filter(InterviewMessage.interview_id == interview.id).order_by(InterviewMessage.created_at).all()
    result = {
        "interview_id": interview.id,
        "status": interview.status,
        "mode": interview.mode,
        "current_question_index": index,
        "question_count": len(plan),
        "current_question": plan[index]["question"] if interview.status == "in_progress" and index < len(plan) else None,
        "messages": [{"speaker": m.speaker, "question_id": m.question_id, "content": m.content} for m in messages],
    }
    db.close()
    return result


@router.post("/{interview_id}/answers")
def answer_interview(interview_id: str, payload: AnswerSubmit, token: str = Depends(require_session)):
    db = SessionLocal()
    candidate = db_candidate(db, token)
    interview = owned_interview(db, interview_id, candidate)
    if interview.mode == "video":
        db.close()
        raise HTTPException(status_code=409, detail={"code": "VIDEO_TRANSCRIPT_REQUIRED", "message": "Video interview answers are collected from the Beyond Presence transcript."})
    plan = interview.question_plan or []
    index = interview.current_question_index
    if payload.client_turn_id:
        existing = db.query(InterviewMessage).filter(
            InterviewMessage.interview_id == interview.id,
            InterviewMessage.speaker == "candidate",
            InterviewMessage.question_id == (plan[index]["id"] if index < len(plan) else None),
            InterviewMessage.content == payload.answer,
        ).first()
        if existing:
            next_question = plan[index + 1]["question"] if index + 1 < len(plan) else None
            db.close()
            return {
                "status": interview.status,
                "current_question_index": min(index + 1, len(plan)),
                "next_question": next_question,
                "complete": index + 1 >= len(plan),
                "duplicate": True,
            }
    try:
        interview, next_question = submit_answer(db, interview, payload.answer.strip())
    except ValueError as exc:
        db.close()
        raise HTTPException(status_code=409, detail={"code": "INVALID_INTERVIEW_STATE", "message": str(exc)})
    complete = interview.current_question_index >= len(plan)
    db.close()
    return {
        "status": interview.status,
        "current_question_index": interview.current_question_index,
        "next_question": next_question,
        "complete": complete,
        "duplicate": False,
    }


@router.post("/{interview_id}/complete")
def complete_interview(interview_id: str, token: str = Depends(require_session)):
    db = SessionLocal()
    candidate = db_candidate(db, token)
    interview = owned_interview(db, interview_id, candidate)
    existing = db.query(EvaluationReport).filter(EvaluationReport.interview_id == interview.id).first()
    if existing:
        db.close()
        return {"report_id": existing.id, "status": existing.completion_status}

    plan = interview.question_plan or []
    if interview.mode == "video":
        video = db.query(VideoSession).filter(
            VideoSession.interview_id == interview.id
        ).order_by(VideoSession.created_at.desc()).first()
        if not video:
            db.close()
            raise HTTPException(status_code=409, detail={"code": "VIDEO_SESSION_NOT_FOUND", "message": "This video interview has no Beyond Presence session."})
        provider = BeyondPresenceService()
        try:
            conversation = provider.get_managed_conversation(video.provider_session_id)
            if conversation is None:
                raise BeyondPresenceError(
                    "VIDEO_CONVERSATION_NOT_STARTED",
                    "The Beyond Presence interview room has not been opened or no transcript is available yet.",
                )
            require_completed_video_call(conversation)
            transcript = provider.get_transcript(conversation["id"])
        except BeyondPresenceError as exc:
            db.close()
            raise HTTPException(status_code=503, detail={"code": exc.code, "message": exc.message})
        video.status = conversation["status"]
        video.ended_at = datetime.utcnow()
        sync_video_transcript(db, interview, transcript)

    index = interview.current_question_index
    complete = index >= len(plan)
    candidate_messages = db.query(InterviewMessage).filter(
        InterviewMessage.interview_id == interview.id,
        InterviewMessage.speaker == "candidate",
    ).order_by(InterviewMessage.created_at).all()
    answers_by_question = {}
    for message in candidate_messages:
        if not message.question_id:
            continue
        previous = answers_by_question.get(message.question_id)
        answers_by_question[message.question_id] = (
            f"{previous}\n{message.content}" if previous else message.content
        )
    answered_ids = set(answers_by_question)
    scored_answers = []
    for q in plan:
        answer = answers_by_question.get(q["id"])
        if answer:
            scored_answers.append({"question_id": q["id"], "answer": answer})

    scored_questions = [q for q in plan if q["id"] in answered_ids]
    report, usage = evaluate_answers(candidate.target_role, scored_questions, scored_answers)
    report["completion_status"] = "complete" if complete else "incomplete"
    report["unanswered_question_count"] = len(plan) - len(scored_answers)

    interview.status = "completed" if complete else "abandoned"
    interview.completed_at = datetime.utcnow()
    db_report = EvaluationReport(
        interview_id=interview.id,
        overall_score=report["overall_score"],
        criterion_scores=report["criterion_scores"],
        question_feedback=report["question_feedback"],
        strengths=report["strengths"],
        improvement_priorities=report["improvement_priorities"],
        practice_plan=report["practice_plan"],
        completion_status=report["completion_status"],
    )
    db.add(db_report)
    db.commit()
    db.refresh(db_report)
    if interview.mode == "video":
        try:
            provider.delete_agent(conversation["agent_id"])
        except BeyondPresenceError:
            logger.exception("Could not remove the completed Beyond Presence interview agent")
    db.close()
    return {"report_id": db_report.id, "status": report["completion_status"], "overall_score": report["overall_score"]}


@router.get("/{interview_id}/report")
def get_report(interview_id: str, token: str = Depends(require_session)):
    db = SessionLocal()
    candidate = db_candidate(db, token)
    interview = owned_interview(db, interview_id, candidate)
    report = db.query(EvaluationReport).filter(EvaluationReport.interview_id == interview.id).first()
    if not report:
        db.close()
        raise HTTPException(status_code=404, detail={"code": "REPORT_NOT_READY", "message": "Complete the interview to generate a report."})
    plan = interview.question_plan or []
    result = {
        "report_id": report.id,
        "overall_score": report.overall_score,
        "performance_label": performance_label(report.overall_score),
        "criterion_scores": report.criterion_scores,
        "question_feedback": report.question_feedback,
        "strengths": report.strengths,
        "improvement_priorities": report.improvement_priorities,
        "practice_plan": report.practice_plan,
        "completion_status": report.completion_status,
        "unanswered_questions": max(0, len(plan) - len(report.question_feedback)),
        "disclaimer": "This is practice feedback, not a hiring decision or objective employability measure.",
    }
    db.close()
    return result


def performance_label(score: int) -> str:
    if score >= 90:
        return "Excellent practice performance"
    if score >= 75:
        return "Strong"
    if score >= 60:
        return "Good foundation"
    if score >= 40:
        return "Developing"
    return "Needs practice"


def require_completed_video_call(conversation: dict) -> None:
    if conversation["status"] != "completed":
        raise HTTPException(
            status_code=409,
            detail={
                "code": "VIDEO_CALL_STILL_ACTIVE",
                "message": "End the call using the controls inside the embedded Beyond Presence player, then refresh the call status.",
            },
        )


@router.post("/{interview_id}/video-session")
def create_video_session(interview_id: str, token: str = Depends(require_session)):
    db = SessionLocal()
    candidate = db_candidate(db, token)
    interview = owned_interview(db, interview_id, candidate)
    if interview.mode != "video":
        db.close()
        raise HTTPException(status_code=409, detail={"code": "VIDEO_MODE_REQUIRED", "message": "Start a video-mode interview before creating a video session."})
    if interview.status != "in_progress":
        db.close()
        raise HTTPException(status_code=409, detail={"code": "INVALID_INTERVIEW_STATE", "message": "This interview is not in progress."})
    existing = db.query(VideoSession).filter(
        VideoSession.interview_id == interview.id
    ).first()
    if existing:
        db.close()
        raise HTTPException(status_code=409, detail={"code": "VIDEO_SESSION_EXISTS", "message": "A video session already exists for this interview. End it to retrieve the transcript."})

    provider = BeyondPresenceService()
    try:
        provider.verify_api_key()
        agent_id = provider.create_agent(candidate.target_role, interview.question_plan or [])
    except BeyondPresenceError as exc:
        db.close()
        status_code = 409 if exc.code == "VIDEO_NOT_CONFIGURED" else 503
        raise HTTPException(status_code=status_code, detail={"code": exc.code, "message": exc.message})

    video = VideoSession(
        interview_id=interview.id,
        provider_session_id=agent_id,
        status="to_start",
    )
    db.add(video)
    db.commit()
    db.refresh(video)
    video_session_id = video.id
    db.close()
    return {
        "video_session_id": video_session_id,
        "provider": "beyond_presence",
        "status": "to_start",
        "embed_url": f"https://bey.chat/{agent_id}",
        "agent_id": agent_id,
    }


@router.get("/{interview_id}/video-session")
def get_video_session(interview_id: str, token: str = Depends(require_session)):
    db = SessionLocal()
    candidate = db_candidate(db, token)
    interview = owned_interview(db, interview_id, candidate)
    if interview.mode != "video":
        db.close()
        raise HTTPException(status_code=409, detail={"code": "VIDEO_MODE_REQUIRED", "message": "This is not a video interview."})
    video = db.query(VideoSession).filter(
        VideoSession.interview_id == interview.id
    ).order_by(VideoSession.created_at.desc()).first()
    if not video:
        db.close()
        raise HTTPException(status_code=404, detail={"code": "VIDEO_SESSION_NOT_FOUND", "message": "No Beyond Presence session was found."})

    provider = BeyondPresenceService()
    try:
        conversation = provider.get_managed_conversation(video.provider_session_id)
        if conversation is None:
            db.close()
            return {
                "status": "to_start",
                "current_question_index": interview.current_question_index,
                "question_count": len(interview.question_plan or []),
                "messages": [],
            }
        transcript = provider.get_transcript(conversation["id"])
    except BeyondPresenceError as exc:
        db.close()
        raise HTTPException(status_code=503, detail={"code": exc.code, "message": exc.message})
    video.status = conversation["status"]
    if conversation["status"] == "completed" and not video.ended_at:
        video.ended_at = datetime.utcnow()
    sync_video_transcript(db, interview, transcript)
    db.commit()
    messages = db.query(InterviewMessage).filter(
        InterviewMessage.interview_id == interview.id
    ).order_by(InterviewMessage.created_at).all()
    result = {
        "status": video.status,
        "current_question_index": interview.current_question_index,
        "question_count": len(interview.question_plan or []),
        "messages": [
            {"speaker": message.speaker, "question_id": message.question_id, "content": message.content}
            for message in messages
        ],
    }
    db.close()
    return result


def _match_question(text: str, plan: list[dict], start_index: int) -> int | None:
    normalized_text = re.sub(r"\W+", "", text.lower())
    if len(normalized_text) < 20:
        return None
    best_index, best_score = None, 0.0
    for index in range(start_index, len(plan)):
        question = re.sub(r"\W+", "", plan[index]["question"].lower())
        score = SequenceMatcher(None, normalized_text, question).ratio()
        if score > best_score:
            best_index, best_score = index, score
    return best_index if best_score >= 0.72 else None


def sync_video_transcript(db: Session, interview: Interview, transcript: list[dict[str, str]]) -> None:
    plan = interview.question_plan or []
    active_question_index = None
    search_from = 0
    db.query(InterviewMessage).filter(
        InterviewMessage.interview_id == interview.id
    ).delete(synchronize_session=False)

    for item in transcript:
        question_id = None
        if item["sender"] == "ai":
            matched_index = _match_question(item["message"], plan, search_from)
            if matched_index is not None:
                active_question_index = matched_index
                search_from = matched_index
        elif active_question_index is not None:
            question_id = plan[active_question_index]["id"]

        if item["sender"] == "ai" and active_question_index is not None:
            question_id = plan[active_question_index]["id"]
        sent_at = datetime.fromisoformat(item["sent_at"].replace("Z", "+00:00"))
        db.add(InterviewMessage(
            interview_id=interview.id,
            speaker="assistant" if item["sender"] == "ai" else "candidate",
            question_id=question_id,
            content=item["message"],
            created_at=sent_at.replace(tzinfo=None),
        ))

    answered_ids = {
        message.question_id
        for message in db.query(InterviewMessage).filter(
            InterviewMessage.interview_id == interview.id,
            InterviewMessage.speaker == "candidate",
            InterviewMessage.question_id.isnot(None),
        ).all()
    }
    interview.current_question_index = 0
    for question in plan:
        if question["id"] not in answered_ids:
            break
        interview.current_question_index += 1
    db.flush()
