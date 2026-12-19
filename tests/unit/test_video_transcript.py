from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import pytest
from fastapi import HTTPException

from app.api.routes.interviews import require_completed_video_call, sync_video_transcript
from app.db.session import Base
from app.models.candidate import Candidate
from app.models.interview import Interview
from app.models.message import InterviewMessage
from app.services.interview_engine import start_interview


def test_video_report_requires_provider_call_to_be_ended():
    with pytest.raises(HTTPException) as error:
        require_completed_video_call({"status": "ongoing"})

    assert error.value.status_code == 409
    assert error.value.detail["code"] == "VIDEO_CALL_STILL_ACTIVE"


def test_text_interview_still_seeds_its_first_question():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(bind=engine)
    db = sessionmaker(bind=engine, expire_on_commit=False)()
    candidate = Candidate(
        session_token="text-interview-regression-token",
        name="Text Test",
        target_role="Python Developer",
    )
    db.add(candidate)
    db.commit()
    interview = Interview(
        candidate_id=candidate.id,
        resume_id="resume_for_text_interview",
        mode="text",
        question_plan=[{"id": "q1", "question": "Tell me about a project."}],
    )
    db.add(interview)
    db.commit()

    start_interview(db, interview)

    first_message = db.query(InterviewMessage).filter(
        InterviewMessage.interview_id == interview.id
    ).one()
    assert first_message.speaker == "assistant"
    assert first_message.content == "Tell me about a project."

    db.close()
    Base.metadata.drop_all(bind=engine)


def test_video_transcript_groups_follow_up_answer_with_current_question():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(bind=engine)
    db = sessionmaker(bind=engine, expire_on_commit=False)()
    candidate = Candidate(
        session_token="video-transcript-test-token",
        name="Video Test",
        target_role="Python Developer",
    )
    db.add(candidate)
    db.commit()
    interview = Interview(
        candidate_id=candidate.id,
        resume_id="resume_for_video_transcript",
        mode="video",
        status="in_progress",
        question_plan=[
            {
                "id": "q1",
                "question": "Tell me about a project you delivered",
            },
            {
                "id": "q2",
                "question": "How did you measure the project's impact?",
            },
        ],
    )
    db.add(interview)
    db.commit()

    sync_video_transcript(db, interview, [
        {"sender": "ai", "message": "Welcome to the interview.", "sent_at": "2025-01-01T10:00:00Z"},
        {"sender": "ai", "message": "Tell me about a project you delivered.", "sent_at": "2025-01-01T10:00:01Z"},
        {"sender": "user", "message": "I built a reporting service.", "sent_at": "2025-01-01T10:00:02Z"},
        {"sender": "ai", "message": "What measurable results did you see?", "sent_at": "2025-01-01T10:00:03Z"},
        {"sender": "user", "message": "It reduced processing time by 30 percent.", "sent_at": "2025-01-01T10:00:04Z"},
        {"sender": "ai", "message": "How did you measure the project's impact?", "sent_at": "2025-01-01T10:00:05Z"},
        {"sender": "user", "message": "We compared processing time before and after.", "sent_at": "2025-01-01T10:00:06Z"},
    ])
    db.commit()

    candidate_messages = db.query(InterviewMessage).filter(
        InterviewMessage.speaker == "candidate"
    ).order_by(InterviewMessage.created_at).all()

    assert interview.current_question_index == 2
    assert [message.question_id for message in candidate_messages] == ["q1", "q1", "q2"]

    db.close()
    Base.metadata.drop_all(bind=engine)
