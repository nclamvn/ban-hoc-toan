"""Assignment management endpoints — teacher-only."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_teacher
from app.database import get_db
from app.models import Assignment, Class, Exercise, Teacher
from app.schemas.classroom import (
    AssignmentCreateRequest,
    AssignmentListResponse,
    AssignmentResponse,
)
from app.services.class_service import verify_class_ownership

router = APIRouter(prefix="/api/assignments", tags=["assignments"])


async def _count_exercises(assignment_id: int, db: AsyncSession) -> int:
    result = await db.execute(
        select(func.count(Exercise.id)).where(
            Exercise.assignment_id == assignment_id
        )
    )
    return result.scalar_one()


@router.post("/", response_model=AssignmentResponse)
async def create_assignment(
    body: AssignmentCreateRequest,
    teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db),
):
    classroom = await verify_class_ownership(body.class_id, teacher, db)

    assignment = Assignment(
        title=body.title,
        description=body.description,
        class_id=body.class_id,
        deadline=body.deadline,
    )
    db.add(assignment)
    await db.commit()
    await db.refresh(assignment)

    return AssignmentResponse(
        id=assignment.id,
        title=assignment.title,
        description=assignment.description,
        class_id=assignment.class_id,
        class_name=classroom.name,
        deadline=assignment.deadline,
        exercise_count=0,
        created_at=assignment.created_at,
    )


@router.get("/", response_model=AssignmentListResponse)
async def list_assignments(
    class_id: int | None = None,
    teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db),
):
    # Join to Class to filter by teacher_id and return class_name
    stmt = (
        select(
            Assignment,
            Class.name.label("class_name"),
            func.count(Exercise.id).label("exercise_count"),
        )
        .join(Class, Class.id == Assignment.class_id)
        .outerjoin(Exercise, Exercise.assignment_id == Assignment.id)
        .where(Class.teacher_id == teacher.id)
        .group_by(Assignment.id, Class.name)
        .order_by(Assignment.created_at.desc())
    )
    if class_id is not None:
        stmt = stmt.where(Assignment.class_id == class_id)

    result = await db.execute(stmt)
    rows = result.all()

    items = [
        AssignmentResponse(
            id=a.id,
            title=a.title,
            description=a.description,
            class_id=a.class_id,
            class_name=cname,
            deadline=a.deadline,
            exercise_count=ex_count,
            created_at=a.created_at,
        )
        for a, cname, ex_count in rows
    ]
    return AssignmentListResponse(assignments=items)


@router.get("/{assignment_id}", response_model=AssignmentResponse)
async def get_assignment(
    assignment_id: int,
    teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db),
):
    assignment = await db.get(Assignment, assignment_id)
    if assignment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Bài giao không tồn tại"
        )
    classroom = await verify_class_ownership(assignment.class_id, teacher, db)
    ex_count = await _count_exercises(assignment.id, db)

    return AssignmentResponse(
        id=assignment.id,
        title=assignment.title,
        description=assignment.description,
        class_id=assignment.class_id,
        class_name=classroom.name,
        deadline=assignment.deadline,
        exercise_count=ex_count,
        created_at=assignment.created_at,
    )
