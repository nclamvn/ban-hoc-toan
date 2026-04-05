"""Model: Bài giao, Câu hỏi, và Solution Blueprint."""
import enum

from sqlalchemy import Column, DateTime, Enum as SQLEnum, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship

from app.models.base import Base, TimestampMixin


class ExerciseType(str, enum.Enum):
    SOLVE_EQUATION = "solve_equation"  # Giải phương trình
    FIND_ROOTS = "find_roots"  # Tìm nghiệm
    WORD_PROBLEM = "word_problem"  # Bài toán thực tế


class SolutionCreatedBy(str, enum.Enum):
    TEACHER_MANUAL = "teacher_manual"
    AI_GENERATED = "ai_generated"
    AI_ASSISTED = "ai_assisted"


class Assignment(TimestampMixin, Base):
    __tablename__ = "assignments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    class_id = Column(Integer, ForeignKey("classes.id"), nullable=False)
    deadline = Column(DateTime, nullable=True)

    # Relationships
    classroom = relationship("Class", back_populates="assignments")
    exercises = relationship(
        "Exercise", back_populates="assignment", cascade="all, delete-orphan"
    )


class Exercise(TimestampMixin, Base):
    __tablename__ = "exercises"

    id = Column(Integer, primary_key=True, autoincrement=True)
    assignment_id = Column(Integer, ForeignKey("assignments.id"), nullable=False)
    content_text = Column(Text, nullable=False)  # Đề bài dạng text
    content_image_url = Column(String(500), nullable=True)  # Đề bài dạng ảnh (nullable)
    exercise_type = Column(
        SQLEnum(ExerciseType), nullable=False, default=ExerciseType.SOLVE_EQUATION
    )
    difficulty = Column(Integer, nullable=False, default=1)  # 1-5

    # Relationships
    assignment = relationship("Assignment", back_populates="exercises")
    solution_blueprint = relationship(
        "SolutionBlueprint",
        back_populates="exercise",
        uselist=False,
        cascade="all, delete-orphan",
    )
    chat_sessions = relationship("ChatSession", back_populates="exercise")


class SolutionBlueprint(TimestampMixin, Base):
    __tablename__ = "solution_blueprints"

    id = Column(Integer, primary_key=True, autoincrement=True)
    exercise_id = Column(
        Integer, ForeignKey("exercises.id"), unique=True, nullable=False
    )
    final_answer = Column(String(500), nullable=False)
    steps = Column(JSONB, nullable=False)  # Array of step objects
    created_by = Column(
        SQLEnum(SolutionCreatedBy),
        nullable=False,
        default=SolutionCreatedBy.AI_GENERATED,
    )

    # Relationships
    exercise = relationship("Exercise", back_populates="solution_blueprint")
