"""Pydantic schemas cho Class & Assignment endpoints."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ClassCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)


class ClassResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    class_code: str
    student_count: int
    created_at: datetime


class ClassListResponse(BaseModel):
    classes: list[ClassResponse]


class StudentInClassResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    display_name: str
    created_at: datetime


class AssignmentCreateRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=255)
    description: str | None = None
    class_id: int
    deadline: datetime | None = None


class AssignmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    description: str | None
    class_id: int
    class_name: str
    deadline: datetime | None
    exercise_count: int
    created_at: datetime


class AssignmentListResponse(BaseModel):
    assignments: list[AssignmentResponse]


class StudentAssignmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    description: str | None
    deadline: datetime | None
    exercise_count: int
    completed_count: int
    is_overdue: bool


class StudentAssignmentListResponse(BaseModel):
    assignments: list[StudentAssignmentResponse]
