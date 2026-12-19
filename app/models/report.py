import uuid
from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class EvaluationReport(Base):
    __tablename__ = "evaluation_reports"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    interview_id: Mapped[str] = mapped_column(ForeignKey("interviews.id"), unique=True)
    overall_score: Mapped[int] = mapped_column(Integer)
    criterion_scores: Mapped[list] = mapped_column(JSON)
    question_feedback: Mapped[list] = mapped_column(JSON)
    strengths: Mapped[list] = mapped_column(JSON)
    improvement_priorities: Mapped[list] = mapped_column(JSON)
    practice_plan: Mapped[list] = mapped_column(JSON)
    completion_status: Mapped[str] = mapped_column(String(16))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
