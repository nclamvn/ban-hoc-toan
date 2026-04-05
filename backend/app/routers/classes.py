"""Class management endpoints — teacher-only."""
from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_teacher
from app.database import get_db
from app.models import Class, Student, Teacher
from app.schemas.classroom import (
    ClassCreateRequest,
    ClassListResponse,
    ClassResponse,
    StudentInClassResponse,
)
from app.services.class_service import (
    generate_unique_class_code,
    verify_class_ownership,
)

router = APIRouter(prefix="/api/classes", tags=["classes"])


@router.post("/", response_model=ClassResponse)
async def create_class(
    body: ClassCreateRequest,
    teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db),
):
    code = await generate_unique_class_code(db)
    classroom = Class(name=body.name, class_code=code, teacher_id=teacher.id)
    db.add(classroom)
    await db.commit()
    await db.refresh(classroom)

    return ClassResponse(
        id=classroom.id,
        name=classroom.name,
        class_code=classroom.class_code,
        student_count=0,
        created_at=classroom.created_at,
    )


@router.get("/", response_model=ClassListResponse)
async def list_classes(
    teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db),
):
    # Query classes with student_count via LEFT JOIN + GROUP BY
    stmt = (
        select(Class, func.count(Student.id).label("student_count"))
        .outerjoin(Student, Student.class_id == Class.id)
        .where(Class.teacher_id == teacher.id)
        .group_by(Class.id)
        .order_by(Class.created_at.desc())
    )
    result = await db.execute(stmt)
    rows = result.all()

    classes = [
        ClassResponse(
            id=c.id,
            name=c.name,
            class_code=c.class_code,
            student_count=count,
            created_at=c.created_at,
        )
        for c, count in rows
    ]
    return ClassListResponse(classes=classes)


@router.get("/{class_id}/students", response_model=list[StudentInClassResponse])
async def list_students(
    class_id: int,
    teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db),
):
    await verify_class_ownership(class_id, teacher, db)

    stmt = (
        select(Student)
        .where(Student.class_id == class_id)
        .order_by(Student.display_name.asc())
    )
    result = await db.execute(stmt)
    students = result.scalars().all()
    return [
        StudentInClassResponse(
            id=s.id, display_name=s.display_name, created_at=s.created_at
        )
        for s in students
    ]
