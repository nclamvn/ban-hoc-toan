"""Model: Lớp học."""
from sqlalchemy import Column, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.models.base import Base, TimestampMixin


class Class(TimestampMixin, Base):
    __tablename__ = "classes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)  # "Lớp 10A1"
    class_code = Column(String(6), unique=True, nullable=False, index=True)  # Mã 6 ký tự
    teacher_id = Column(Integer, ForeignKey("teachers.id"), nullable=False)

    # Relationships
    teacher = relationship("Teacher", back_populates="classes")
    students = relationship(
        "Student", back_populates="classroom", cascade="all, delete-orphan"
    )
    assignments = relationship(
        "Assignment", back_populates="classroom", cascade="all, delete-orphan"
    )
