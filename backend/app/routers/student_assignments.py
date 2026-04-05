"""Student-facing assignment + exercise endpoints."""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_student
from app.database import get_db
from app.models import (
    Assignment,
    ChatSession,
    Exercise,
    SessionStatus,
    Student,
)
from app.schemas.classroom import (
    StudentAssignmentListResponse,
    StudentAssignmentResponse,
)
from app.schemas.exercise import (
    StudentExerciseListResponse,
    StudentExerciseResponse,
)

router = APIRouter(prefix="/api/student", tags=["student"])


@router.get("/assignments", response_model=StudentAssignmentListResponse)
async def list_my_assignments(
    student: Student = Depends(get_current_student),
    db: AsyncSession = Depends(get_db),
):
    stmt = (
        select(Assignment, func.count(Exercise.id).label("exercise_count"))
        .outerjoin(Exercise, Exercise.assignment_id == Assignment.id)
        .where(Assignment.class_id == student.class_id)
        .group_by(Assignment.id)
    )
    result = await db.execute(stmt)
    rows = result.all()

    now = datetime.utcnow()
    items: list[StudentAssignmentResponse] = []
    for assignment, ex_count in rows:
        completed_stmt = (
            select(func.count(func.distinct(ChatSession.exercise_id)))
            .select_from(ChatSession)
            .join(Exercise, Exercise.id == ChatSession.exercise_id)
            .where(
                and_(
                    Exercise.assignment_id == assignment.id,
                    ChatSession.student_id == student.id,
                    ChatSession.status == SessionStatus.COMPLETED,
                )
            )
        )
        completed_res = await db.execute(completed_stmt)
        completed_count = completed_res.scalar_one()

        is_overdue = (
            assignment.deadline is not None
            and assignment.deadline < now
            and completed_count < ex_count
        )
        items.append(
            StudentAssignmentResponse(
                id=assignment.id,
                title=assignment.title,
                description=assignment.description,
                deadline=assignment.deadline,
                exercise_count=ex_count,
                completed_count=completed_count,
                is_overdue=is_overdue,
            )
        )

    items.sort(key=lambda a: (a.deadline is None, a.deadline or datetime.max))
    return StudentAssignmentListResponse(assignments=items)


def _session_status_to_str(
    sessions_for_ex: list[ChatSession],
) -> str:
    if not sessions_for_ex:
        return "not_started"
    # latest by created_at
    latest = max(sessions_for_ex, key=lambda s: s.created_at)
    if latest.status == SessionStatus.COMPLETED:
        return "completed"
    if latest.status == SessionStatus.ESCALATED:
        return "escalated"
    return "in_progress"


@router.get(
    "/assignments/{assignment_id}/exercises",
    response_model=StudentExerciseListResponse,
)
async def list_my_exercises(
    assignment_id: int,
    student: Student = Depends(get_current_student),
    db: AsyncSession = Depends(get_db),
):
    # Verify student belongs to assignment's class
    assignment = await db.get(Assignment, assignment_id)
    if assignment is None or assignment.class_id != student.class_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Bài giao không tồn tại"
        )

    ex_stmt = (
        select(Exercise)
        .where(Exercise.assignment_id == assignment_id)
        .order_by(Exercise.id.asc())
    )
    ex_result = await db.execute(ex_stmt)
    exercises = ex_result.scalars().all()

    session_stmt = select(ChatSession).where(
        and_(
            ChatSession.student_id == student.id,
            ChatSession.exercise_id.in_([e.id for e in exercises])
            if exercises
            else False,
        )
    )
    if exercises:
        sess_result = await db.execute(session_stmt)
        all_sessions = list(sess_result.scalars().all())
    else:
        all_sessions = []

    sessions_by_exercise: dict[int, list[ChatSession]] = {}
    for s in all_sessions:
        sessions_by_exercise.setdefault(s.exercise_id, []).append(s)

    items = [
        StudentExerciseResponse(
            id=e.id,
            content_text=e.content_text,
            exercise_type=e.exercise_type,
            difficulty=e.difficulty,
            status=_session_status_to_str(sessions_by_exercise.get(e.id, [])),
        )
        for e in exercises
    ]
    return StudentExerciseListResponse(
        exercises=items, assignment_title=assignment.title
    )
