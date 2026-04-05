"""Chat endpoints for students."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.deps import get_current_student
from app.database import get_db
from app.models import (
    Assignment,
    ChatMessage,
    ChatSession,
    Exercise,
    MessageRole,
    SessionStatus,
    Student,
)
from app.schemas.chat import (
    ChatExerciseInfo,
    ChatHistoryResponse,
    ChatMessageResponse,
    ChatMessageResult,
    ChatSendRequest,
    ChatStartRequest,
    ChatStartResponse,
)
from app.services.scaffolding import (
    MAX_MESSAGES_PER_SESSION,
    ScaffoldingEngine,
)

router = APIRouter(prefix="/api/student/chat", tags=["chat"])


async def _verify_exercise_in_student_class(
    exercise_id: int, student: Student, db: AsyncSession
) -> Exercise:
    stmt = (
        select(Exercise)
        .join(Assignment, Assignment.id == Exercise.assignment_id)
        .where(
            and_(
                Exercise.id == exercise_id,
                Assignment.class_id == student.class_id,
            )
        )
        .options(selectinload(Exercise.solution_blueprint))
    )
    result = await db.execute(stmt)
    exercise = result.scalar_one_or_none()
    if exercise is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Câu hỏi không tồn tại hoặc không thuộc lớp của bạn",
        )
    return exercise


def _msg_to_response(m: ChatMessage) -> ChatMessageResponse:
    return ChatMessageResponse(
        id=m.id,
        role=m.role.value,
        content_text=m.content_text,
        hint_level_used=m.hint_level_used,
        step_reference=m.step_reference,
        created_at=m.created_at,
    )


@router.post("/start", response_model=ChatStartResponse)
async def start_chat(
    body: ChatStartRequest,
    student: Student = Depends(get_current_student),
    db: AsyncSession = Depends(get_db),
):
    exercise = await _verify_exercise_in_student_class(body.exercise_id, student, db)
    total_steps = len(exercise.solution_blueprint.steps)

    engine = ScaffoldingEngine(db)
    session, welcome, is_new = await engine.start_or_resume_session(
        student.id, body.exercise_id
    )
    await db.commit()
    await db.refresh(session)

    # Load messages
    msg_stmt = (
        select(ChatMessage)
        .where(ChatMessage.session_id == session.id)
        .order_by(ChatMessage.created_at.asc(), ChatMessage.id.asc())
        .limit(100)
    )
    msg_result = await db.execute(msg_stmt)
    messages = [_msg_to_response(m) for m in msg_result.scalars().all()]

    return ChatStartResponse(
        session_id=session.id,
        exercise=ChatExerciseInfo(
            id=exercise.id,
            content_text=exercise.content_text,
            exercise_type=exercise.exercise_type.value,
            difficulty=exercise.difficulty,
        ),
        assignment_id=exercise.assignment_id,
        messages=messages,
        welcome_message=welcome,
        current_step=session.current_step,
        total_steps=total_steps,
        current_hint_level=session.current_hint_level,
        status=session.status.value,
    )


@router.post("/{session_id}/message", response_model=ChatMessageResult)
async def send_message(
    session_id: int,
    body: ChatSendRequest,
    student: Student = Depends(get_current_student),
    db: AsyncSession = Depends(get_db),
):
    # Ownership + status check
    session = await db.get(ChatSession, session_id)
    if session is None or session.student_id != student.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Session không tồn tại"
        )
    if session.status != SessionStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Session đã {session.status.value}, không thể gửi tin nhắn",
        )

    # Rate limit per session
    count_result = await db.execute(
        select(func.count(ChatMessage.id)).where(
            ChatMessage.session_id == session_id
        )
    )
    msg_count = count_result.scalar_one()
    if msg_count >= MAX_MESSAGES_PER_SESSION:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Bạn đã gửi quá nhiều tin nhắn. Thử lại sau nhé!",
        )

    # 1. Save student message
    student_msg = ChatMessage(
        session_id=session_id,
        role=MessageRole.STUDENT,
        content_text=body.message_text,
        content_image_url=body.message_image_url,
        hint_level_used=None,
        step_reference=session.current_step,
    )
    db.add(student_msg)
    await db.flush()

    # 2. Process
    engine = ScaffoldingEngine(db)
    result = await engine.process_student_message(
        session_id=session_id,
        student_id=student.id,
        message_text=body.message_text,
        message_image_url=body.message_image_url,
    )

    # 3. Save bot message
    bot_msg = ChatMessage(
        session_id=session_id,
        role=MessageRole.BOT,
        content_text=result["bot_message"],
        hint_level_used=result["hint_level_used"],
        step_reference=result["current_step"],
    )
    db.add(bot_msg)
    await db.commit()

    return ChatMessageResult(
        bot_message=result["bot_message"],
        hint_level_used=result["hint_level_used"],
        current_step=result["current_step"],
        total_steps=result["total_steps"],
        current_hint_level=result["current_hint_level"],
        is_correct=result["is_correct"],
        is_completed=result["is_completed"],
        is_escalated=result["is_escalated"],
    )


@router.get("/{session_id}/history", response_model=ChatHistoryResponse)
async def get_history(
    session_id: int,
    student: Student = Depends(get_current_student),
    db: AsyncSession = Depends(get_db),
):
    session = await db.get(ChatSession, session_id)
    if session is None or session.student_id != student.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Session không tồn tại"
        )

    ex_result = await db.execute(
        select(Exercise)
        .where(Exercise.id == session.exercise_id)
        .options(selectinload(Exercise.solution_blueprint))
    )
    exercise = ex_result.scalar_one()
    total_steps = len(exercise.solution_blueprint.steps)

    msg_stmt = (
        select(ChatMessage)
        .where(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.asc(), ChatMessage.id.asc())
        .limit(100)
    )
    msg_result = await db.execute(msg_stmt)
    messages = [_msg_to_response(m) for m in msg_result.scalars().all()]

    return ChatHistoryResponse(
        session_id=session.id,
        status=session.status.value,
        messages=messages,
        current_step=session.current_step,
        total_steps=total_steps,
    )
