"""Model: Học sinh."""
from sqlalchemy import Column, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.models.base import Base, TimestampMixin


class Student(TimestampMixin, Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, autoincrement=True)
    display_name = Column(String(100), nullable=False)  # HS tự nhập
    class_id = Column(Integer, ForeignKey("classes.id"), nullable=False)

    # Relationships
    classroom = relationship("Class", back_populates="students")
    chat_sessions = relationship(
        "ChatSession", back_populates="student", cascade="all, delete-orphan"
    )
