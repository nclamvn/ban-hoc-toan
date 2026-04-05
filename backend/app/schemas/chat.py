"""Pydantic schemas for Chat endpoints."""
from datetime import datetime

from pydantic import BaseModel, Field


class ChatStartRequest(BaseModel):
    exercise_id: int


class ChatMessageResponse(BaseModel):
    id: int
    role: str  # "student" | "bot"
    content_text: str
    hint_level_used: int | None
    step_reference: int | None
    created_at: datetime


class ChatExerciseInfo(BaseModel):
    id: int
    content_text: str
    exercise_type: str
    difficulty: int


class ChatStartResponse(BaseModel):
    session_id: int
    exercise: ChatExerciseInfo
    assignment_id: int
    messages: list[ChatMessageResponse]
    welcome_message: str
    current_step: int
    total_steps: int
    current_hint_level: int
    status: str


class ChatSendRequest(BaseModel):
    message_text: str = Field(..., min_length=1, max_length=1000)
    message_image_url: str | None = None


class ChatMessageResult(BaseModel):
    bot_message: str
    hint_level_used: int
    current_step: int
    total_steps: int
    current_hint_level: int
    is_correct: bool | None
    is_completed: bool
    is_escalated: bool


class ChatHistoryResponse(BaseModel):
    session_id: int
    status: str
    messages: list[ChatMessageResponse]
    current_step: int
    total_steps: int
