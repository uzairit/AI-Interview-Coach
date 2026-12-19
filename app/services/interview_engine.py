from datetime import datetime

from app.models.interview import Interview
from app.models.message import InterviewMessage


def start_interview(db, interview: Interview) -> Interview:
    interview.status = "in_progress"
    interview.started_at = datetime.utcnow()
    plan = interview.question_plan or []
    if plan and interview.mode == "text":
        db.add(InterviewMessage(
            interview_id=interview.id,
            speaker="assistant",
            question_id=plan[0]["id"],
            content=plan[0]["question"],
        ))
    db.commit()
    db.refresh(interview)
    return interview


def submit_answer(db, interview: Interview, answer: str) -> tuple[Interview, str | None]:
    plan = interview.question_plan or []
    index = interview.current_question_index
    if interview.status != "in_progress":
        raise ValueError("This interview is not in progress.")
    if index >= len(plan):
        raise ValueError("This interview has already completed.")

    question = plan[index]
    db.add(InterviewMessage(
        interview_id=interview.id,
        speaker="candidate",
        question_id=question["id"],
        content=answer,
    ))
    index += 1
    interview.current_question_index = index
    next_question = None
    if index < len(plan):
        next_question = plan[index]["question"]
        db.add(InterviewMessage(
            interview_id=interview.id,
            speaker="assistant",
            question_id=plan[index]["id"],
            content=next_question,
        ))
    db.commit()
    db.refresh(interview)
    return interview, next_question
