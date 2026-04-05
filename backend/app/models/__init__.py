"""Export tất cả models để Alembic và app nhìn thấy."""
from app.models.base import Base, TimestampMixin
from app.models.teacher import Teacher
from app.models.classroom import Class
from app.models.student import Student
from app.models.assignment import (
    Assignment,
    Exercise,
    SolutionBlueprint,
    ExerciseType,
    SolutionCreatedBy,
)
from app.models.chat import ChatSession, ChatMessage, SessionStatus, MessageRole
from app.models.escalation import Escalation

__all__ = [
    "Base",
    "TimestampMixin",
    "Teacher",
    "Class",
    "Student",
    "Assignment",
    "Exercise",
    "SolutionBlueprint",
    "ExerciseType",
    "SolutionCreatedBy",
    "ChatSession",
    "ChatMessage",
    "SessionStatus",
    "MessageRole",
    "Escalation",
]
