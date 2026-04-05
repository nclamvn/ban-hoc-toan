"""Model: Escalation — khi HS kẹt sau 3 lần gợi ý."""
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer
from sqlalchemy.orm import relationship

from app.models.base import Base, TimestampMixin


class Escalation(TimestampMixin, Base):
    __tablename__ = "escalations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(
        Integer, ForeignKey("chat_sessions.id"), unique=True, nullable=False
    )
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    exercise_id = Column(Integer, ForeignKey("exercises.id"), nullable=False)
    stuck_at_step = Column(Integer, nullable=False)
    hint_levels_exhausted = Column(Integer, nullable=False, default=3)
    teacher_notified = Column(Boolean, nullable=False, default=True)
    teacher_resolved = Column(Boolean, nullable=False, default=False)
    resolved_at = Column(DateTime, nullable=True)

    # Relationships
    session = relationship("ChatSession", back_populates="escalation")
    student = relationship("Student")
    exercise = relationship("Exercise")
