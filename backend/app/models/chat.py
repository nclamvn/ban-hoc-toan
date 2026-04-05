"""Model: Chat sessions và messages."""
import enum

from sqlalchemy import Column, Enum as SQLEnum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.models.base import Base, TimestampMixin


class SessionStatus(str, enum.Enum):
    ACTIVE = "active"
    COMPLETED = "completed"
    ESCALATED = "escalated"


class MessageRole(str, enum.Enum):
    STUDENT = "student"
    BOT = "bot"


class ChatSession(TimestampMixin, Base):
    __tablename__ = "chat_sessions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    exercise_id = Column(Integer, ForeignKey("exercises.id"), nullable=False)
    status = Column(
        SQLEnum(SessionStatus), nullable=False, default=SessionStatus.ACTIVE
    )
    current_hint_level = Column(Integer, nullable=False, default=0)  # 0-3
    current_step = Column(Integer, nullable=False, default=1)  # Bước đang giải

    # Relationships
    student = relationship("Student", back_populates="chat_sessions")
    exercise = relationship("Exercise", back_populates="chat_sessions")
    messages = relationship(
        "ChatMessage",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="ChatMessage.created_at",
    )
    escalation = relationship("Escalation", back_populates="session", uselist=False)


class ChatMessage(TimestampMixin, Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(Integer, ForeignKey("chat_sessions.id"), nullable=False)
    role = Column(SQLEnum(MessageRole), nullable=False)
    content_text = Column(Text, nullable=False)
    content_image_url = Column(String(500), nullable=True)
    hint_level_used = Column(Integer, nullable=True)  # null nếu role=student
    step_reference = Column(Integer, nullable=True)  # Bước liên quan

    # Relationships
    session = relationship("ChatSession", back_populates="messages")
