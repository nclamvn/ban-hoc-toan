"""Auth endpoints: teacher register/login + student join."""
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.security import create_access_token, hash_password, verify_password
from app.database import get_db
from app.models import Class, Student, Teacher
from app.schemas.auth import (
    StudentJoinRequest,
    StudentResponse,
    TeacherLoginRequest,
    TeacherRegisterRequest,
    TeacherResponse,
    TokenResponse,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


# --- Teacher ---
@router.post("/teacher/register", response_model=TokenResponse)
async def teacher_register(
    body: TeacherRegisterRequest, db: AsyncSession = Depends(get_db)
):
    existing = await db.execute(select(Teacher).where(Teacher.email == body.email))
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Email đã được đăng ký"
        )

    teacher = Teacher(
        name=body.name,
        email=body.email,
        password_hash=hash_password(body.password),
    )
    db.add(teacher)
    await db.commit()
    await db.refresh(teacher)

    token = create_access_token(
        {"sub": teacher.id, "role": "teacher"},
        timedelta(days=settings.teacher_token_expire_days),
    )
    return TokenResponse(
        access_token=token,
        role="teacher",
        user=TeacherResponse(id=teacher.id, name=teacher.name, email=teacher.email),
    )


@router.post("/teacher/login", response_model=TokenResponse)
async def teacher_login(
    body: TeacherLoginRequest, db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Teacher).where(Teacher.email == body.email))
    teacher = result.scalar_one_or_none()
    if not teacher or not verify_password(body.password, teacher.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email hoặc mật khẩu không đúng",
        )

    token = create_access_token(
        {"sub": teacher.id, "role": "teacher"},
        timedelta(days=settings.teacher_token_expire_days),
    )
    return TokenResponse(
        access_token=token,
        role="teacher",
        user=TeacherResponse(id=teacher.id, name=teacher.name, email=teacher.email),
    )


# --- Student ---
@router.post("/student/join", response_model=TokenResponse)
async def student_join(
    body: StudentJoinRequest, db: AsyncSession = Depends(get_db)
):
    # 1. Lookup class by code
    result = await db.execute(
        select(Class).where(Class.class_code == body.class_code)
    )
    classroom = result.scalar_one_or_none()
    if classroom is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Mã lớp không tồn tại"
        )

    # 2. Find-or-create student (reconnect if same name in same class)
    existing = await db.execute(
        select(Student).where(
            Student.display_name == body.display_name,
            Student.class_id == classroom.id,
        )
    )
    student = existing.scalar_one_or_none()
    if student is None:
        student = Student(
            display_name=body.display_name, class_id=classroom.id
        )
        db.add(student)
        await db.commit()
        await db.refresh(student)

    # 3. Create JWT
    token = create_access_token(
        {"sub": student.id, "role": "student", "class_id": classroom.id},
        timedelta(hours=settings.student_token_expire_hours),
    )
    return TokenResponse(
        access_token=token,
        role="student",
        user=StudentResponse(
            id=student.id,
            display_name=student.display_name,
            class_id=classroom.id,
            class_name=classroom.name,
        ),
    )
