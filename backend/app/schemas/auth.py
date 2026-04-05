"""Pydantic schemas for Auth endpoints."""
import re
from typing import Union

from pydantic import BaseModel, Field, field_validator

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_CLASS_CODE_RE = re.compile(r"^[A-Z0-9]{6}$")


# --- Teacher ---
class TeacherRegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., min_length=6, max_length=100)

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        v = v.strip().lower()
        if not _EMAIL_RE.match(v):
            raise ValueError("Invalid email format")
        return v


class TeacherLoginRequest(BaseModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower()


class TeacherResponse(BaseModel):
    id: int
    name: str
    email: str


# --- Student ---
class StudentJoinRequest(BaseModel):
    class_code: str = Field(..., min_length=6, max_length=6)
    display_name: str = Field(..., min_length=1, max_length=50)

    @field_validator("class_code")
    @classmethod
    def validate_class_code(cls, v: str) -> str:
        v = v.strip().upper()
        if not _CLASS_CODE_RE.match(v):
            raise ValueError("class_code must be 6 uppercase alphanumeric characters")
        return v

    @field_validator("display_name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        return v.strip()


class StudentResponse(BaseModel):
    id: int
    display_name: str
    class_id: int
    class_name: str


# --- Token ---
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str  # "teacher" | "student"
    user: Union[TeacherResponse, StudentResponse]
