"""Teacher dashboard endpoints: overview + escalations + chat viewer."""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.deps import get_current_teacher
from app.database import get_db
from app.models import (
    Assignment,
    ChatMessage,
    ChatSession,
    Class,
    Escalation,
    Exercise,
    MessageRole,
    SessionStatus,
    Student,
    Teacher,
)
from app.schemas.chat import ChatMessageResponse
from app.schemas.dashboard import (
    EscalationListResponse,
    EscalationResponse,
    EscalationSummary,
    ResolveEscalationRequest,
    TeacherChatHistoryResponse,
    TeacherOverviewResponse,
)

router = APIRouter(prefix="/api/teacher", tags=["teacher-dashboard"])

_TRUNCATE = 100


def _truncate_text(text: str, max_len: int = _TRUNCATE) -> str:
    if len(text) <= max_len:
        return text
    return text[: max_len - 1].rstrip() + "…"


async def _escalation_to_summary(
    db: AsyncSession,
    escalation: Escalation,
    student: Student,
    classroom: Class,
    exercise: Exercise,
) -> EscalationSummary:
    # total_steps: len(solution_blueprint.steps) — load if not eager
    total_steps = 0
    if exercise.solution_blueprint is not None:
        total_steps = len(exercise.solution_blueprint.steps)
    return EscalationSummary(
        id=escalation.id,
        student_name=student.display_name,
        class_name=classroom.name,
        exercise_content_text=_truncate_text(exercise.content_text),
        exercise_difficulty=exercise.difficulty,
        stuck_at_step=escalation.stuck_at_step,
        total_steps=total_steps,
        teacher_resolved=escalation.teacher_resolved,
        created_at=escalation.created_at,
        resolved_at=escalation.resolved_at,
        session_id=escalation.session_id,
    )


async def _query_escalations_for_teacher(
    db: AsyncSession,
    teacher_id: int,
    resolved: bool | None = None,
    class_id: int | None = None,
    limit: int | None = None,
) -> list[EscalationSummary]:
    stmt = (
        select(Escalation, Student, Class, Exercise)
        .join(Student, Student.id == Escalation.student_id)
        .join(Class, Class.id == Student.class_id)
        .join(Exercise, Exercise.id == Escalation.exercise_id)
        .where(Class.teacher_id == teacher_id)
        .options(selectinload(Exercise.solution_blueprint))
    )
    if resolved is not None:
        stmt = stmt.where(Escalation.teacher_resolved.is_(resolved))
    if class_id is not None:
        stmt = stmt.where(Class.id == class_id)
    # Unresolved first (False = 0), then resolved (True = 1), then DESC created_at
    stmt = stmt.order_by(
        Escalation.teacher_resolved.asc(), Escalation.created_at.desc()
    )
    if limit is not None:
        stmt = stmt.limit(limit)
    result = await db.execute(stmt)
    rows = result.all()
    return [
        await _escalation_to_summary(db, esc, student, classroom, exercise)
        for esc, student, classroom, exercise in rows
    ]


@router.get("/overview", response_model=TeacherOverviewResponse)
async def get_overview(
    teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db),
):
    # counts via subqueries
    classes_count = (
        await db.execute(
            select(func.count(Class.id)).where(Class.teacher_id == teacher.id)
        )
    ).scalar_one()

    students_count = (
        await db.execute(
            select(func.count(Student.id))
            .join(Class, Class.id == Student.class_id)
            .where(Class.teacher_id == teacher.id)
        )
    ).scalar_one()

    assignments_count = (
        await db.execute(
            select(func.count(Assignment.id))
            .join(Class, Class.id == Assignment.class_id)
            .where(Class.teacher_id == teacher.id)
        )
    ).scalar_one()

    active_escalations_count = (
        await db.execute(
            select(func.count(Escalation.id))
            .join(Student, Student.id == Escalation.student_id)
            .join(Class, Class.id == Student.class_id)
            .where(
                and_(
                    Class.teacher_id == teacher.id,
                    Escalation.teacher_resolved.is_(False),
                )
            )
        )
    ).scalar_one()

    recent = await _query_escalations_for_teacher(
        db, teacher.id, limit=5
    )

    return TeacherOverviewResponse(
        total_classes=classes_count,
        total_students=students_count,
        total_assignments=assignments_count,
        active_escalations=active_escalations_count,
        recent_escalations=recent,
    )


@router.get("/escalations", response_model=EscalationListResponse)
async def list_escalations(
    resolved: bool | None = None,
    class_id: int | None = None,
    teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db),
):
    items = await _query_escalations_for_teacher(
        db, teacher.id, resolved=resolved, class_id=class_id
    )
    unresolved_count = sum(1 for e in items if not e.teacher_resolved)
    # If filtered to resolved=False, unresolved_count = len(items). Else count all unresolved.
    if resolved is None:
        total_unresolved = unresolved_count
    elif resolved is False:
        total_unresolved = len(items)
    else:
        # compute separately
        total_unresolved = (
            await db.execute(
                select(func.count(Escalation.id))
                .join(Student, Student.id == Escalation.student_id)
                .join(Class, Class.id == Student.class_id)
                .where(
                    and_(
                        Class.teacher_id == teacher.id,
                        Escalation.teacher_resolved.is_(False),
                    )
                )
            )
        ).scalar_one()

    return EscalationListResponse(
        escalations=items, total_unresolved=total_unresolved
    )


async def _verify_session_access(
    session_id: int, teacher_id: int, db: AsyncSession
) -> tuple[ChatSession, Student, Class, Exercise]:
    stmt = (
        select(ChatSession, Student, Class, Exercise)
        .join(Student, Student.id == ChatSession.student_id)
        .join(Class, Class.id == Student.class_id)
        .join(Exercise, Exercise.id == ChatSession.exercise_id)
        .where(ChatSession.id == session_id)
        .options(selectinload(Exercise.solution_blueprint))
    )
    result = await db.execute(stmt)
    row = result.first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Session không tồn tại"
        )
    session, student, classroom, exercise = row
    if classroom.teacher_id != teacher_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Không có quyền xem session này",
        )
    return session, student, classroom, exercise


@router.get(
    "/sessions/{session_id}/history", response_model=TeacherChatHistoryResponse
)
async def view_student_chat(
    session_id: int,
    teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db),
):
    session, student, classroom, exercise = await _verify_session_access(
        session_id, teacher.id, db
    )
    total_steps = len(exercise.solution_blueprint.steps)

    msg_stmt = (
        select(ChatMessage)
        .where(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.asc(), ChatMessage.id.asc())
        .limit(200)
    )
    msg_result = await db.execute(msg_stmt)
    messages = [
        ChatMessageResponse(
            id=m.id,
            role=m.role.value,
            content_text=m.content_text,
            hint_level_used=m.hint_level_used,
            step_reference=m.step_reference,
            created_at=m.created_at,
        )
        for m in msg_result.scalars().all()
    ]

    # Load escalation if exists
    esc_result = await db.execute(
        select(Escalation).where(Escalation.session_id == session_id)
    )
    esc = esc_result.scalar_one_or_none()
    escalation_summary = None
    if esc is not None:
        escalation_summary = await _escalation_to_summary(
            db, esc, student, classroom, exercise
        )

    return TeacherChatHistoryResponse(
        student_name=student.display_name,
        class_name=classroom.name,
        exercise_content_text=exercise.content_text,
        exercise_difficulty=exercise.difficulty,
        session_status=session.status.value,
        current_step=session.current_step,
        total_steps=total_steps,
        messages=messages,
        escalation=escalation_summary,
    )


@router.patch(
    "/escalations/{escalation_id}/resolve", response_model=EscalationResponse
)
async def resolve_escalation(
    escalation_id: int,
    body: ResolveEscalationRequest,
    teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db),
):
    escalation = await db.get(Escalation, escalation_id)
    if escalation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Escalation không tồn tại"
        )

    # Ownership check via session → student → class
    session, student, classroom, exercise = await _verify_session_access(
        escalation.session_id, teacher.id, db
    )

    escalation.teacher_resolved = True
    escalation.resolved_at = datetime.utcnow()

    if body.action == "reopen":
        session.status = SessionStatus.ACTIVE
        session.current_hint_level = 0
        # Append bot reopen message
        reopen_msg = ChatMessage(
            session_id=session.id,
            role=MessageRole.BOT,
            content_text="Thầy/cô đã xem bài của bạn rồi. Thử lại bước này nha! 💪",
            hint_level_used=None,
            step_reference=session.current_step,
        )
        db.add(reopen_msg)
        message = "Đã mở lại cho HS"
    else:
        message = "Đã giải quyết"

    await db.commit()
    await db.refresh(escalation)
    return EscalationResponse(
        id=escalation.id,
        teacher_resolved=escalation.teacher_resolved,
        resolved_at=escalation.resolved_at,
        session_status=session.status.value,
        message=message,
    )
