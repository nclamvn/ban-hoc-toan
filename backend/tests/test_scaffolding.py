"""Tests for Scaffolding Engine — runs with MOCK_AI=True."""
import uuid

# Force MOCK_AI before importing app
from app.config import settings

settings.mock_ai = True

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.services.scaffolding import (  # noqa: E402
    detect_intent,
    normalize_answer,
)

client = TestClient(app)

SAMPLE_BLUEPRINT = {
    "final_answer": "x₁ = 2, x₂ = 3",
    "steps": [
        {
            "step": 1,
            "description": "Xác định a, b, c",
            "hint_level_1": "Nhìn dạng tổng quát PT bậc hai nha",
            "hint_level_2": "So với ax² + bx + c = 0, tìm a, b, c",
            "hint_level_3": "a=1, b=-5, vậy c bằng mấy?",
            "expected_result": "a=1, b=-5, c=6",
        },
        {
            "step": 2,
            "description": "Tính delta",
            "hint_level_1": "Công thức delta",
            "hint_level_2": "Δ = b² - 4ac",
            "hint_level_3": "Δ = 25 - 24 = ?",
            "expected_result": "1",
        },
        {
            "step": 3,
            "description": "Tìm nghiệm",
            "hint_level_1": "Công thức nghiệm",
            "hint_level_2": "x = (-b ± √Δ) / 2a",
            "hint_level_3": "x = (5 ± 1)/2",
            "expected_result": "x₁=3, x₂=2",
        },
    ],
}


def _headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _setup_exercise_and_student() -> tuple[str, int]:
    """Return (student_token, exercise_id) ready for chat."""
    # Teacher
    teacher_email = f"t-{uuid.uuid4().hex[:8]}@demo.com"
    tr = client.post(
        "/api/auth/teacher/register",
        json={"name": "T", "email": teacher_email, "password": "abc123"},
    )
    t_token = tr.json()["access_token"]

    # Class
    cr = client.post(
        "/api/classes/", json={"name": "C"}, headers=_headers(t_token)
    )
    class_id = cr.json()["id"]
    class_code = cr.json()["class_code"]

    # Assignment
    ar = client.post(
        "/api/assignments/",
        json={"title": "A", "class_id": class_id},
        headers=_headers(t_token),
    )
    assign_id = ar.json()["id"]

    # Exercise
    er = client.post(
        f"/api/assignments/{assign_id}/exercises/",
        json={
            "content_text": "Giải PT: x² - 5x + 6 = 0",
            "exercise_type": "solve_equation",
            "difficulty": 1,
            "solution_blueprint": SAMPLE_BLUEPRINT,
        },
        headers=_headers(t_token),
    )
    exercise_id = er.json()["id"]

    # Student join
    name = f"HS-{uuid.uuid4().hex[:6]}"
    sj = client.post(
        "/api/auth/student/join",
        json={"class_code": class_code, "display_name": name},
    )
    return sj.json()["access_token"], exercise_id


# ============================================================================
# Intent Detection
# ============================================================================


def test_detect_intent_answer():
    assert detect_intent("delta = 1") == "answer"
    assert detect_intent("a=1, b=-5, c=6") == "answer"


def test_detect_intent_ask_answer():
    assert detect_intent("cho đáp án đi") == "ask_for_answer"
    assert detect_intent("cho mình kết quả") == "ask_for_answer"


def test_detect_intent_hint():
    assert detect_intent("gợi ý đi") == "ask_for_hint"
    assert detect_intent("mình không biết") == "ask_for_hint"
    assert detect_intent("bí quá") == "ask_for_hint"


def test_detect_intent_greeting():
    assert detect_intent("chào bạn") == "greeting"
    assert detect_intent("hello") == "greeting"


# ============================================================================
# Normalize Answer
# ============================================================================


def test_normalize_exact_match():
    assert normalize_answer("a=1, b=-5, c=6") == normalize_answer("a=1, b=-5, c=6")


def test_normalize_unicode_subscripts():
    assert normalize_answer("x₁ = 2, x₂ = 3") == normalize_answer("x1=2, x2=3")


def test_normalize_connectives():
    assert normalize_answer("x1=2 và x2=3") == normalize_answer("x1=2, x2=3")


def test_normalize_order_independent():
    # Sorted comma-separated
    assert normalize_answer("x2=3, x1=2") == normalize_answer("x1=2, x2=3")


def test_normalize_wrong():
    assert normalize_answer("a=1, b=5, c=6") != normalize_answer("a=1, b=-5, c=6")


# ============================================================================
# Session Flow
# ============================================================================


def test_start_new_session():
    token, ex_id = _setup_exercise_and_student()
    r = client.post(
        "/api/student/chat/start",
        json={"exercise_id": ex_id},
        headers=_headers(token),
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["session_id"] > 0
    assert body["current_step"] == 1
    assert body["total_steps"] == 3
    assert body["current_hint_level"] == 0
    assert body["status"] == "active"
    assert "x² - 5x + 6" in body["welcome_message"] or len(body["welcome_message"]) > 0


def test_resume_existing_session():
    token, ex_id = _setup_exercise_and_student()
    r1 = client.post(
        "/api/student/chat/start",
        json={"exercise_id": ex_id},
        headers=_headers(token),
    )
    sid1 = r1.json()["session_id"]

    # Send a message
    client.post(
        f"/api/student/chat/{sid1}/message",
        json={"message_text": "hi"},
        headers=_headers(token),
    )

    # Start again
    r2 = client.post(
        "/api/student/chat/start",
        json={"exercise_id": ex_id},
        headers=_headers(token),
    )
    assert r2.json()["session_id"] == sid1
    assert len(r2.json()["messages"]) >= 2  # welcome + student + bot


def test_correct_answer_advances_step():
    token, ex_id = _setup_exercise_and_student()
    r = client.post(
        "/api/student/chat/start",
        json={"exercise_id": ex_id},
        headers=_headers(token),
    )
    sid = r.json()["session_id"]

    # Correct answer for step 1
    m = client.post(
        f"/api/student/chat/{sid}/message",
        json={"message_text": "a=1, b=-5, c=6"},
        headers=_headers(token),
    )
    assert m.status_code == 200, m.text
    body = m.json()
    assert body["is_correct"] is True
    assert body["current_step"] == 2
    assert body["current_hint_level"] == 0


def test_normalized_match_advances():
    token, ex_id = _setup_exercise_and_student()
    r = client.post(
        "/api/student/chat/start",
        json={"exercise_id": ex_id},
        headers=_headers(token),
    )
    sid = r.json()["session_id"]

    m = client.post(
        f"/api/student/chat/{sid}/message",
        json={"message_text": "a = 1 và b = -5 và c = 6"},
        headers=_headers(token),
    )
    assert m.json()["is_correct"] is True


def test_wrong_answer_increases_hint():
    token, ex_id = _setup_exercise_and_student()
    r = client.post(
        "/api/student/chat/start",
        json={"exercise_id": ex_id},
        headers=_headers(token),
    )
    sid = r.json()["session_id"]

    m = client.post(
        f"/api/student/chat/{sid}/message",
        json={"message_text": "a=1, b=5, c=6"},  # wrong sign
        headers=_headers(token),
    )
    body = m.json()
    assert body["is_correct"] is False
    assert body["current_hint_level"] == 1
    assert body["hint_level_used"] == 1
    # Bot message should contain hint_level_1 text
    assert "dạng tổng quát" in body["bot_message"] or "Chưa đúng" in body["bot_message"]


def test_four_wrong_answers_escalate():
    token, ex_id = _setup_exercise_and_student()
    r = client.post(
        "/api/student/chat/start",
        json={"exercise_id": ex_id},
        headers=_headers(token),
    )
    sid = r.json()["session_id"]

    last = None
    for _ in range(4):
        last = client.post(
            f"/api/student/chat/{sid}/message",
            json={"message_text": "a=9, b=9, c=9"},
            headers=_headers(token),
        ).json()
    assert last["is_escalated"] is True

    # Next message should fail (session not ACTIVE)
    r2 = client.post(
        f"/api/student/chat/{sid}/message",
        json={"message_text": "hello"},
        headers=_headers(token),
    )
    assert r2.status_code == 400


def test_complete_all_steps():
    token, ex_id = _setup_exercise_and_student()
    r = client.post(
        "/api/student/chat/start",
        json={"exercise_id": ex_id},
        headers=_headers(token),
    )
    sid = r.json()["session_id"]

    answers = ["a=1, b=-5, c=6", "1", "x₁=3, x₂=2"]
    last = None
    for ans in answers:
        last = client.post(
            f"/api/student/chat/{sid}/message",
            json={"message_text": ans},
            headers=_headers(token),
        ).json()
    assert last["is_completed"] is True
    assert last["is_correct"] is True


def test_ask_for_answer_deflect():
    token, ex_id = _setup_exercise_and_student()
    r = client.post(
        "/api/student/chat/start",
        json={"exercise_id": ex_id},
        headers=_headers(token),
    )
    sid = r.json()["session_id"]

    m = client.post(
        f"/api/student/chat/{sid}/message",
        json={"message_text": "cho đáp án đi"},
        headers=_headers(token),
    ).json()
    assert m["is_correct"] is None
    assert m["current_hint_level"] == 0  # not increased
    assert "đoán" in m["bot_message"] or "tự" in m["bot_message"]


def test_ask_for_hint_increases_level():
    token, ex_id = _setup_exercise_and_student()
    r = client.post(
        "/api/student/chat/start",
        json={"exercise_id": ex_id},
        headers=_headers(token),
    )
    sid = r.json()["session_id"]

    m = client.post(
        f"/api/student/chat/{sid}/message",
        json={"message_text": "gợi ý đi"},
        headers=_headers(token),
    ).json()
    assert m["current_hint_level"] == 1


def test_send_to_completed_session_fails():
    token, ex_id = _setup_exercise_and_student()
    r = client.post(
        "/api/student/chat/start",
        json={"exercise_id": ex_id},
        headers=_headers(token),
    )
    sid = r.json()["session_id"]
    for ans in ["a=1, b=-5, c=6", "1", "x₁=3, x₂=2"]:
        client.post(
            f"/api/student/chat/{sid}/message",
            json={"message_text": ans},
            headers=_headers(token),
        )
    r2 = client.post(
        f"/api/student/chat/{sid}/message",
        json={"message_text": "more"},
        headers=_headers(token),
    )
    assert r2.status_code == 400


def test_chat_history_ordered():
    token, ex_id = _setup_exercise_and_student()
    r = client.post(
        "/api/student/chat/start",
        json={"exercise_id": ex_id},
        headers=_headers(token),
    )
    sid = r.json()["session_id"]
    client.post(
        f"/api/student/chat/{sid}/message",
        json={"message_text": "hi"},
        headers=_headers(token),
    )
    client.post(
        f"/api/student/chat/{sid}/message",
        json={"message_text": "a=1, b=-5, c=6"},
        headers=_headers(token),
    )

    h = client.get(
        f"/api/student/chat/{sid}/history", headers=_headers(token)
    )
    assert h.status_code == 200
    body = h.json()
    assert len(body["messages"]) >= 4  # welcome + 2 student + 2 bot
    # ordered ascending
    timestamps = [m["created_at"] for m in body["messages"]]
    assert timestamps == sorted(timestamps)
