"""
Scaffolding Engine — Core tutoring logic.

Design principle: Bot KHÔNG tự giải toán. Bot chỉ so khớp câu trả lời HS với
expected_result trong blueprint, chọn hint theo level, wrap bằng giọng thân thiện.
"""
import json
import random
import re
from datetime import datetime
from typing import Any

import httpx
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import settings
from app.models import (
    ChatMessage,
    ChatSession,
    Escalation,
    Exercise,
    MessageRole,
    SessionStatus,
    SolutionBlueprint,
)

CLAUDE_API_URL = "https://api.anthropic.com/v1/messages"
CLAUDE_MODEL = "claude-sonnet-4-20250514"
MAX_MESSAGES_PER_SESSION = 50
BOT_MESSAGE_MAX_LEN = 500

DEFLECT_RESPONSES = [
    "Ê thử đoán trước đi! Bạn nghĩ kết quả bước này là gì? 😄",
    "Hmm mình không cho đáp án đâu, nhưng thử đoán xem? Sai cũng không sao! 💪",
    "Nè, nghĩ 30 giây rồi đoán 1 con số. Mình check cho!",
    "Hehe đáp án phải tự tìm chứ! Thử đoán đi, mình gợi ý nếu sai 😄",
    "Thử đoán trước nha! Kiểu A hay B hay C gì đó, mình sẽ nói đúng hay sai",
]

PRAISE_RESPONSES = [
    "Đúng rồi! 🔥",
    "Chuẩn luôn! 💯",
    "Xịn quá! ✨",
    "Ok perfect!",
    "Yep đúng!",
]

COMPLETED_RESPONSES = [
    "Yooo xong rồi nè! 🔥 Bạn giỏi ghê!",
    "Tuyệt vời! Hoàn thành cả bài rồi 💯",
    "Xong! Chúc mừng bạn đã giải xong bài này 🎉",
]

# Intent detection patterns
_ASK_ANSWER_RE = re.compile(
    r"(cho.*đáp.*án|đáp.*án.*đi|đáp.*án.*luôn|answer.*now|cho.*mình.*kết.*quả|kết.*quả.*đi|cho.*kết.*quả)",
    re.IGNORECASE,
)
_ASK_HINT_RE = re.compile(
    r"(gợi.*ý|gợi.ý|hint|giúp.*mình|giúp.*với|không.*biết|bí.*quá|bí.*rồi|không.*hiểu|chưa.*hiểu|help)",
    re.IGNORECASE,
)
_GREETING_RE = re.compile(
    r"^(hi|hey|hello|chào|yo|xin chào|hế lô|halo)\b",
    re.IGNORECASE,
)

# Unicode subscripts map
_SUBSCRIPT_MAP = str.maketrans({
    "₀": "0", "₁": "1", "₂": "2", "₃": "3", "₄": "4",
    "₅": "5", "₆": "6", "₇": "7", "₈": "8", "₉": "9",
})


def normalize_answer(text: str) -> str:
    """Normalize for exact matching. See spec 4.1."""
    t = text.strip().lower()
    t = t.translate(_SUBSCRIPT_MAP)
    # Replace connectives with comma
    t = re.sub(r"\s+và\s+|\s+and\s+|;", ",", t)
    # Collapse whitespace
    t = re.sub(r"\s+", " ", t)
    # Remove whitespace around = and around commas
    t = re.sub(r"\s*=\s*", "=", t)
    t = re.sub(r"\s*,\s*", ",", t)
    # Normalize trailing ".0": "1.0" -> "1" (only at token boundary)
    t = re.sub(r"(\b\d+)\.0+\b", r"\1", t)
    # Remove leading zeros on integers: "01" -> "1"
    t = re.sub(r"\b0+(\d+)\b", r"\1", t)
    # Sort comma-separated parts
    if "," in t:
        parts = [p.strip() for p in t.split(",") if p.strip()]
        parts.sort()
        t = ",".join(parts)
    return t


def detect_intent(message: str) -> str:
    """Classify student intent by keyword matching (no AI)."""
    if _GREETING_RE.match(message.strip()):
        return "greeting"
    if _ASK_ANSWER_RE.search(message):
        return "ask_for_answer"
    if _ASK_HINT_RE.search(message):
        return "ask_for_hint"
    return "answer"


def _truncate(text: str, max_len: int = BOT_MESSAGE_MAX_LEN) -> str:
    if len(text) <= max_len:
        return text
    return text[: max_len - 1].rstrip() + "…"


class ScaffoldingEngine:
    def __init__(self, db: AsyncSession):
        self.db = db

    # ------------------------------------------------------------------ load

    async def _load_session_with_blueprint(
        self, session_id: int, student_id: int
    ) -> tuple[ChatSession, Exercise, SolutionBlueprint]:
        stmt = (
            select(ChatSession)
            .where(
                and_(
                    ChatSession.id == session_id,
                    ChatSession.student_id == student_id,
                )
            )
            .options(
                selectinload(ChatSession.exercise).selectinload(
                    Exercise.solution_blueprint
                )
            )
        )
        result = await self.db.execute(stmt)
        session = result.scalar_one_or_none()
        if session is None:
            raise ValueError("Session not found")
        exercise = session.exercise
        blueprint = exercise.solution_blueprint
        if blueprint is None:
            raise ValueError("Exercise missing solution blueprint")
        return session, exercise, blueprint

    async def _load_exercise_with_blueprint(
        self, exercise_id: int
    ) -> tuple[Exercise, SolutionBlueprint]:
        stmt = (
            select(Exercise)
            .where(Exercise.id == exercise_id)
            .options(selectinload(Exercise.solution_blueprint))
        )
        result = await self.db.execute(stmt)
        exercise = result.scalar_one_or_none()
        if exercise is None:
            raise ValueError("Exercise not found")
        if exercise.solution_blueprint is None:
            raise ValueError("Exercise missing solution blueprint")
        return exercise, exercise.solution_blueprint

    # -------------------------------------------------------------- lifecycle

    async def start_or_resume_session(
        self, student_id: int, exercise_id: int
    ) -> tuple[ChatSession, str, bool]:
        """
        Returns (session, welcome_message, is_new).
        Caller must commit.
        """
        # Try find existing ACTIVE session
        existing_stmt = select(ChatSession).where(
            and_(
                ChatSession.student_id == student_id,
                ChatSession.exercise_id == exercise_id,
                ChatSession.status == SessionStatus.ACTIVE,
            )
        )
        existing_result = await self.db.execute(existing_stmt)
        existing = existing_result.scalar_one_or_none()

        exercise, blueprint = await self._load_exercise_with_blueprint(exercise_id)
        steps = blueprint.steps

        if existing:
            current_step_data = steps[existing.current_step - 1]
            welcome = (
                f"Ê bạn quay lại rồi! Mình đang ở bước {existing.current_step}: "
                f"{current_step_data.get('description', '')}. Tiếp tục nha!"
            )
            return existing, welcome, False

        # Create new session
        session = ChatSession(
            student_id=student_id,
            exercise_id=exercise_id,
            status=SessionStatus.ACTIVE,
            current_step=1,
            current_hint_level=0,
        )
        self.db.add(session)
        await self.db.flush()

        first_step = steps[0]
        welcome = (
            f"Chào bạn! 👋 Bài hôm nay: {exercise.content_text}\n\n"
            f"Mình sẽ cùng bạn giải từng bước nha. Bước đầu: "
            f"{first_step.get('description', '')}. Bạn thử làm xem!"
        )
        # Save welcome as bot message
        welcome_msg = ChatMessage(
            session_id=session.id,
            role=MessageRole.BOT,
            content_text=welcome,
            hint_level_used=None,
            step_reference=1,
        )
        self.db.add(welcome_msg)
        return session, welcome, True

    # -------------------------------------------------------------- processing

    async def process_student_message(
        self,
        session_id: int,
        student_id: int,
        message_text: str,
        message_image_url: str | None = None,
    ) -> dict[str, Any]:
        session, exercise, blueprint = await self._load_session_with_blueprint(
            session_id, student_id
        )
        if session.status != SessionStatus.ACTIVE:
            raise ValueError(f"Session is {session.status.value}, not ACTIVE")

        steps = blueprint.steps
        total_steps = len(steps)
        current_step_data = steps[session.current_step - 1]

        # Image-only message fallback
        if message_image_url and not message_text.strip():
            return self._build_result(
                session,
                total_steps,
                bot_message="Mình chưa đọc được ảnh, bạn gõ ra giúp mình nha! 📝",
                hint_level_used=session.current_hint_level,
                is_correct=None,
                is_completed=False,
                is_escalated=False,
            )

        intent = detect_intent(message_text)

        if intent == "ask_for_answer":
            return self._handle_ask_for_answer(session, total_steps)
        if intent == "ask_for_hint":
            return await self._handle_give_hint(
                session, current_step_data, total_steps
            )
        if intent == "greeting":
            return self._handle_off_topic(
                session, current_step_data, total_steps, is_greeting=True
            )

        # intent == "answer"
        return await self._handle_answer(
            session, current_step_data, message_text, steps, total_steps
        )

    # ------------------------------------------------------------- handlers

    def _handle_ask_for_answer(
        self, session: ChatSession, total_steps: int
    ) -> dict[str, Any]:
        return self._build_result(
            session,
            total_steps,
            bot_message=random.choice(DEFLECT_RESPONSES),
            hint_level_used=session.current_hint_level,
            is_correct=None,
            is_completed=False,
            is_escalated=False,
        )

    async def _handle_give_hint(
        self, session: ChatSession, step_data: dict, total_steps: int
    ) -> dict[str, Any]:
        # Increase hint level (cap at 3)
        if session.current_hint_level >= 3:
            # Already at max: escalate
            return await self._escalate(session, total_steps)
        session.current_hint_level += 1
        hint_text = step_data.get(f"hint_level_{session.current_hint_level}", "")
        wrapped = f"Ok để mình gợi ý nha: {hint_text}"
        return self._build_result(
            session,
            total_steps,
            bot_message=_truncate(wrapped),
            hint_level_used=session.current_hint_level,
            is_correct=None,
            is_completed=False,
            is_escalated=False,
        )

    def _handle_off_topic(
        self,
        session: ChatSession,
        step_data: dict,
        total_steps: int,
        is_greeting: bool = False,
    ) -> dict[str, Any]:
        desc = step_data.get("description", "")
        if is_greeting:
            msg = (
                f"Ê chào bạn! Mình đang ở bước {session.current_step}: {desc}. "
                f"Thử giải xem?"
            )
        else:
            msg = (
                f"Haha ok, quay lại bài nha. Bước {session.current_step}: {desc} "
                f"— bạn thử chưa?"
            )
        return self._build_result(
            session,
            total_steps,
            bot_message=msg,
            hint_level_used=session.current_hint_level,
            is_correct=None,
            is_completed=False,
            is_escalated=False,
        )

    async def _handle_answer(
        self,
        session: ChatSession,
        step_data: dict,
        student_answer: str,
        all_steps: list,
        total_steps: int,
    ) -> dict[str, Any]:
        expected = step_data.get("expected_result", "")
        description = step_data.get("description", "")
        is_correct = await self._evaluate_answer(
            student_answer, expected, description
        )

        if is_correct:
            # Advance or complete
            if session.current_step >= total_steps:
                # Completed
                session.status = SessionStatus.COMPLETED
                return self._build_result(
                    session,
                    total_steps,
                    bot_message=random.choice(COMPLETED_RESPONSES),
                    hint_level_used=session.current_hint_level,
                    is_correct=True,
                    is_completed=True,
                    is_escalated=False,
                )
            # Advance
            session.current_step += 1
            session.current_hint_level = 0
            next_step = all_steps[session.current_step - 1]
            praise = random.choice(PRAISE_RESPONSES)
            bot_msg = (
                f"{praise} Bước tiếp: {next_step.get('description', '')}"
            )
            return self._build_result(
                session,
                total_steps,
                bot_message=_truncate(bot_msg),
                hint_level_used=0,
                is_correct=True,
                is_completed=False,
                is_escalated=False,
                step_completed=True,
            )

        # Wrong answer → escalate or give hint
        if session.current_hint_level >= 3:
            return await self._escalate(session, total_steps)

        session.current_hint_level += 1
        hint_text = step_data.get(
            f"hint_level_{session.current_hint_level}", ""
        )
        wrapped = f"Chưa đúng nè, thử lại: {hint_text}"
        return self._build_result(
            session,
            total_steps,
            bot_message=_truncate(wrapped),
            hint_level_used=session.current_hint_level,
            is_correct=False,
            is_completed=False,
            is_escalated=False,
        )

    async def _escalate(
        self, session: ChatSession, total_steps: int
    ) -> dict[str, Any]:
        session.status = SessionStatus.ESCALATED

        # Upsert: check existing escalation (happens if GV đã reopen trước đó)
        existing_result = await self.db.execute(
            select(Escalation).where(Escalation.session_id == session.id)
        )
        escalation = existing_result.scalar_one_or_none()

        if escalation is not None:
            # Re-escalate: update existing record (UNIQUE constraint prevents insert)
            escalation.teacher_resolved = False
            escalation.resolved_at = None
            escalation.stuck_at_step = session.current_step
            escalation.hint_levels_exhausted = 3
            escalation.teacher_notified = True
            escalation.created_at = datetime.utcnow()
        else:
            escalation = Escalation(
                session_id=session.id,
                student_id=session.student_id,
                exercise_id=session.exercise_id,
                stuck_at_step=session.current_step,
                hint_levels_exhausted=3,
                teacher_notified=True,
                teacher_resolved=False,
            )
            self.db.add(escalation)
        return self._build_result(
            session,
            total_steps,
            bot_message="Bài này hơi khó thiệt, để mình nhờ thầy/cô hỗ trợ bạn nha! 💪",
            hint_level_used=session.current_hint_level,
            is_correct=False,
            is_completed=False,
            is_escalated=True,
        )

    def _build_result(
        self,
        session: ChatSession,
        total_steps: int,
        *,
        bot_message: str,
        hint_level_used: int,
        is_correct: bool | None,
        is_completed: bool,
        is_escalated: bool,
        step_completed: bool = False,
    ) -> dict[str, Any]:
        return {
            "bot_message": bot_message,
            "hint_level_used": hint_level_used,
            "current_step": session.current_step,
            "total_steps": total_steps,
            "current_hint_level": session.current_hint_level,
            "is_correct": is_correct,
            "is_completed": is_completed,
            "is_escalated": is_escalated,
            "step_completed": step_completed,
        }

    # ---------------------------------------------------------- ai matching

    async def _evaluate_answer(
        self, student_answer: str, expected_result: str, step_description: str
    ) -> bool:
        """Layer 1 exact/normalized, fallback Layer 2 semantic via Claude."""
        # Layer 1
        if normalize_answer(student_answer) == normalize_answer(expected_result):
            return True
        # Substring match: if expected is short and contained in normalized student
        norm_expected = normalize_answer(expected_result)
        norm_student = normalize_answer(student_answer)
        if norm_expected and norm_expected in norm_student:
            return True

        # Layer 2 — semantic via Claude
        if settings.mock_ai or not settings.anthropic_api_key:
            return False

        try:
            async with httpx.AsyncClient(
                timeout=settings.ai_evaluate_timeout
            ) as client:
                response = await client.post(
                    CLAUDE_API_URL,
                    headers={
                        "x-api-key": settings.anthropic_api_key,
                        "anthropic-version": "2023-06-01",
                        "content-type": "application/json",
                    },
                    json={
                        "model": CLAUDE_MODEL,
                        "max_tokens": 10,
                        "system": (
                            "Bạn đánh giá xem câu trả lời của học sinh có đúng ý với "
                            "kết quả mong đợi không. Chỉ trả lời YES hoặc NO."
                        ),
                        "messages": [
                            {
                                "role": "user",
                                "content": (
                                    f"Học sinh trả lời: '{student_answer}'\n"
                                    f"Kết quả mong đợi: '{expected_result}'\n"
                                    f"Bước đang giải: '{step_description}'\n"
                                    f"Có đúng ý không? YES/NO"
                                ),
                            }
                        ],
                    },
                )
            if response.status_code != 200:
                return False
            data = response.json()
            text = data.get("content", [{}])[0].get("text", "").strip().upper()
            return text.startswith("YES")
        except (httpx.HTTPError, json.JSONDecodeError, KeyError, IndexError):
            return False
