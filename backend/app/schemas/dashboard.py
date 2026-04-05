"""Schemas for Teacher Dashboard endpoints."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.chat import ChatMessageResponse


class EscalationSummary(BaseModel):
    id: int
    student_name: str
    class_name: str
    exercise_content_text: str
    exercise_difficulty: int
    stuck_at_step: int
    total_steps: int
    teacher_resolved: bool
    created_at: datetime
    resolved_at: datetime | None
    session_id: int


class EscalationListResponse(BaseModel):
    escalations: list[EscalationSummary]
    total_unresolved: int


class TeacherOverviewResponse(BaseModel):
    total_classes: int
    total_students: int
    total_assignments: int
    active_escalations: int
    recent_escalations: list[EscalationSummary]


class TeacherChatHistoryResponse(BaseModel):
    student_name: str
    class_name: str
    exercise_content_text: str
    exercise_difficulty: int
    session_status: str
    current_step: int
    total_steps: int
    messages: list[ChatMessageResponse]
    escalation: EscalationSummary | None


class ResolveEscalationRequest(BaseModel):
    action: Literal["resolve", "reopen"] = Field(...)


class EscalationResponse(BaseModel):
    id: int
    teacher_resolved: bool
    resolved_at: datetime | None
    session_status: str
    message: str
