from pydantic import BaseModel, Field, field_validator
from typing import Literal


class InterviewQuestion(BaseModel):
    id: str
    category: str
    question: str
    competencies: list[str] = Field(default_factory=list)
    resume_evidence: list[str] = Field(default_factory=list)
    expected_answer_signals: list[str] = Field(default_factory=list)


class InterviewCreate(BaseModel):
    resume_id: str
    mode: Literal["text", "video"] = "text"


class AnswerSubmit(BaseModel):
    answer: str = Field(min_length=1, max_length=5000)
    client_turn_id: str | None = None

    @field_validator("answer", mode="before")
    @classmethod
    def reject_blank_answer(cls, value: str) -> str:
        return value.strip() if isinstance(value, str) else value
