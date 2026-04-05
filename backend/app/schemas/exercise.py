"""Pydantic schemas for Exercise endpoints."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models import ExerciseType


class SolutionStepSchema(BaseModel):
    step: int
    description: str
    hint_level_1: str = ""
    hint_level_2: str = ""
    hint_level_3: str = ""
    expected_result: str


class SolutionBlueprintSchema(BaseModel):
    final_answer: str
    steps: list[SolutionStepSchema]


class ExerciseCreateRequest(BaseModel):
    content_text: str = Field(..., min_length=1)
    exercise_type: ExerciseType = ExerciseType.SOLVE_EQUATION
    difficulty: int = Field(..., ge=1, le=5)
    solution_blueprint: SolutionBlueprintSchema


class ExerciseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    content_text: str
    content_image_url: str | None
    exercise_type: ExerciseType
    difficulty: int
    solution_blueprint: SolutionBlueprintSchema
    created_at: datetime


class ExerciseListResponse(BaseModel):
    exercises: list[ExerciseResponse]
    assignment_title: str
    assignment_id: int


class AIGenerateRequest(BaseModel):
    exercise_type: ExerciseType = ExerciseType.SOLVE_EQUATION
    count: int = Field(..., ge=1, le=10)
    difficulty: int = Field(..., ge=1, le=5)


class AIGenerateResponse(BaseModel):
    exercises: list[ExerciseCreateRequest]


# --- Student-facing ---
class StudentExerciseResponse(BaseModel):
    id: int
    content_text: str
    exercise_type: ExerciseType
    difficulty: int
    status: str  # "not_started" | "in_progress" | "completed" | "escalated"


class StudentExerciseListResponse(BaseModel):
    exercises: list[StudentExerciseResponse]
    assignment_title: str
