from pydantic import BaseModel, Field


class CriterionScore(BaseModel):
    criterion: str
    weight: float
    score: int = Field(ge=0, le=5)
    percentage: int = Field(ge=0, le=100)
    rationale: str
    evidence: list[str] = Field(default_factory=list)


class QuestionFeedback(BaseModel):
    question_id: str
    question: str
    answer: str
    scores: dict[str, int] = Field(default_factory=dict)
    strengths: list[str] = Field(default_factory=list)
    improvements: list[str] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)
