import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.session import Base
from app.models.candidate import Candidate
from app.models.interview import Interview
from app.models.message import InterviewMessage
from app.schemas.interview import AnswerSubmit
from app.services.interview_engine import start_interview, submit_answer


@pytest.fixture
def interview_db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    db = sessionmaker(bind=engine, expire_on_commit=False)()
    candidate = Candidate(
        session_token="engine-test-token",
        name="Interview Test",
        target_role="Python Developer",
    )
    db.add(candidate)
    db.commit()
    interview = Interview(
        candidate_id=candidate.id,
        resume_id="engine-test-resume",
        mode="text",
        status="created",
        question_plan=[
            {"id": "q1", "question": "Describe a project."},
            {"id": "q2", "question": "What was its impact?"},
        ],
    )
    db.add(interview)
    db.commit()
    yield db, interview
    db.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_answer_schema_strips_whitespace_and_rejects_blank():
    assert AnswerSubmit(answer="  A clear response  ").answer == "A clear response"
    with pytest.raises(ValidationError):
        AnswerSubmit(answer=" \n\t ")


def test_answer_progression_records_current_answer_and_next_question(interview_db):
    db, interview = interview_db
    start_interview(db, interview)

    interview, next_question = submit_answer(db, interview, "I built a reporting service.")

    assert interview.current_question_index == 1
    assert next_question == "What was its impact?"
    messages = db.query(InterviewMessage).filter(
        InterviewMessage.interview_id == interview.id
    ).all()
    assert {
        (message.speaker, message.question_id, message.content)
        for message in messages
    } == {
        ("assistant", "q1", "Describe a project."),
        ("candidate", "q1", "I built a reporting service."),
        ("assistant", "q2", "What was its impact?"),
    }


def test_final_answer_returns_no_next_question_and_further_answers_are_rejected(interview_db):
    db, interview = interview_db
    start_interview(db, interview)
    interview, _ = submit_answer(db, interview, "A project with a measured outcome.")

    interview, next_question = submit_answer(db, interview, "We reduced processing time.")

    assert interview.current_question_index == 2
    assert next_question is None
    with pytest.raises(ValueError, match="already completed"):
        submit_answer(db, interview, "An answer after the final question.")


def test_answer_is_rejected_when_interview_is_not_in_progress(interview_db):
    db, interview = interview_db
    with pytest.raises(ValueError, match="not in progress"):
        submit_answer(db, interview, "An answer before interview start.")
