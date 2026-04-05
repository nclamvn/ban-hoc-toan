"""Tests for teacher dashboard + escalation endpoints."""
import uuid

# MOCK_AI for scaffolding-driven escalations
from app.config import settings

settings.mock_ai = True

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

client = TestClient(app)

SAMPLE_BLUEPRINT = {
    "final_answer": "x = 1",
    "steps": [
        {
            "step": 1,
            "description": "Bước đầu",
            "hint_level_1": "h1",
            "hint_level_2": "h2",
            "hint_level_3": "h3",
            "expected_result": "correct-answer",
        },
    ],
}


def _headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _setup_scenario() -> dict:
    """Register teacher + class + assignment + exercise + student."""
    t_email = f"t-{uuid.uuid4().hex[:8]}@demo.com"
    tr = client.post(
        "/api/auth/teacher/register",
        json={"name": "Cô A", "email": t_email, "password": "abc123"},
    )
    t_token = tr.json()["access_token"]

    cr = client.post(
        "/api/classes/", json={"name": "Lớp 10X"}, headers=_headers(t_token)
    )
    class_id = cr.json()["id"]
    class_code = cr.json()["class_code"]

    ar = client.post(
        "/api/assignments/",
        json={"title": "Bài", "class_id": class_id},
        headers=_headers(t_token),
    )
    assign_id = ar.json()["id"]

    er = client.post(
        f"/api/assignments/{assign_id}/exercises/",
        json={
            "content_text": "Bài toán test",
            "exercise_type": "solve_equation",
            "difficulty": 1,
            "solution_blueprint": SAMPLE_BLUEPRINT,
        },
        headers=_headers(t_token),
    )
    exercise_id = er.json()["id"]

    name = f"HS-{uuid.uuid4().hex[:6]}"
    sj = client.post(
        "/api/auth/student/join",
        json={"class_code": class_code, "display_name": name},
    )
    s_token = sj.json()["access_token"]

    return {
        "t_token": t_token,
        "s_token": s_token,
        "class_id": class_id,
        "exercise_id": exercise_id,
        "student_name": name,
    }


def _escalate_student(s_token: str, exercise_id: int) -> int:
    """Drive a student session to ESCALATED. Returns session_id."""
    r = client.post(
        "/api/student/chat/start",
        json={"exercise_id": exercise_id},
        headers=_headers(s_token),
    )
    sid = r.json()["session_id"]
    # 4 wrong answers → escalated
    for _ in range(4):
        client.post(
            f"/api/student/chat/{sid}/message",
            json={"message_text": "sai rồi"},
            headers=_headers(s_token),
        )
    return sid


# ============================================================================


def test_overview_counts():
    ctx = _setup_scenario()
    # Trigger escalation
    _escalate_student(ctx["s_token"], ctx["exercise_id"])

    r = client.get("/api/teacher/overview", headers=_headers(ctx["t_token"]))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["total_classes"] >= 1
    assert body["total_students"] >= 1
    assert body["total_assignments"] >= 1
    assert body["active_escalations"] >= 1
    assert len(body["recent_escalations"]) >= 1


def test_list_escalations_unresolved():
    ctx = _setup_scenario()
    _escalate_student(ctx["s_token"], ctx["exercise_id"])

    r = client.get(
        "/api/teacher/escalations?resolved=false",
        headers=_headers(ctx["t_token"]),
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert len(body["escalations"]) >= 1
    for e in body["escalations"]:
        assert e["teacher_resolved"] is False
    assert body["total_unresolved"] >= 1


def test_list_escalations_filter_class():
    ctx = _setup_scenario()
    _escalate_student(ctx["s_token"], ctx["exercise_id"])

    r = client.get(
        f"/api/teacher/escalations?class_id={ctx['class_id']}",
        headers=_headers(ctx["t_token"]),
    )
    assert r.status_code == 200
    for e in r.json()["escalations"]:
        # class_name field — we indirectly check via non-empty list
        assert "class_name" in e


def test_view_student_chat():
    ctx = _setup_scenario()
    sid = _escalate_student(ctx["s_token"], ctx["exercise_id"])

    r = client.get(
        f"/api/teacher/sessions/{sid}/history",
        headers=_headers(ctx["t_token"]),
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["student_name"] == ctx["student_name"]
    assert body["class_name"] == "Lớp 10X"
    assert body["session_status"] == "escalated"
    assert len(body["messages"]) >= 4  # welcome + 4 student + 4 bot
    assert body["escalation"] is not None
    assert body["escalation"]["stuck_at_step"] == 1


def test_view_chat_wrong_teacher():
    ctx_a = _setup_scenario()
    sid = _escalate_student(ctx_a["s_token"], ctx_a["exercise_id"])

    # Teacher B
    tb_email = f"tb-{uuid.uuid4().hex[:8]}@demo.com"
    tbr = client.post(
        "/api/auth/teacher/register",
        json={"name": "Cô B", "email": tb_email, "password": "abc123"},
    )
    t_b = tbr.json()["access_token"]

    r = client.get(
        f"/api/teacher/sessions/{sid}/history", headers=_headers(t_b)
    )
    assert r.status_code == 403


def test_resolve_escalation():
    ctx = _setup_scenario()
    _escalate_student(ctx["s_token"], ctx["exercise_id"])

    # Find the escalation
    list_r = client.get(
        "/api/teacher/escalations?resolved=false",
        headers=_headers(ctx["t_token"]),
    )
    esc_id = list_r.json()["escalations"][0]["id"]

    r = client.patch(
        f"/api/teacher/escalations/{esc_id}/resolve",
        json={"action": "resolve"},
        headers=_headers(ctx["t_token"]),
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["teacher_resolved"] is True
    assert body["session_status"] == "escalated"  # stays escalated


def test_reopen_escalation():
    ctx = _setup_scenario()
    sid = _escalate_student(ctx["s_token"], ctx["exercise_id"])

    list_r = client.get(
        "/api/teacher/escalations?resolved=false",
        headers=_headers(ctx["t_token"]),
    )
    esc_id = list_r.json()["escalations"][0]["id"]

    r = client.patch(
        f"/api/teacher/escalations/{esc_id}/resolve",
        json={"action": "reopen"},
        headers=_headers(ctx["t_token"]),
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["teacher_resolved"] is True
    assert body["session_status"] == "active"

    # Student can now continue
    hist_r = client.get(
        f"/api/teacher/sessions/{sid}/history",
        headers=_headers(ctx["t_token"]),
    )
    bot_texts = [
        m["content_text"]
        for m in hist_r.json()["messages"]
        if m["role"] == "bot"
    ]
    assert any("Thầy/cô đã xem" in t for t in bot_texts)


def test_reopen_wrong_teacher():
    ctx_a = _setup_scenario()
    _escalate_student(ctx_a["s_token"], ctx_a["exercise_id"])
    list_r = client.get(
        "/api/teacher/escalations?resolved=false",
        headers=_headers(ctx_a["t_token"]),
    )
    esc_id = list_r.json()["escalations"][0]["id"]

    tb_email = f"tb-{uuid.uuid4().hex[:8]}@demo.com"
    tbr = client.post(
        "/api/auth/teacher/register",
        json={"name": "Cô B", "email": tb_email, "password": "abc123"},
    )
    t_b = tbr.json()["access_token"]

    r = client.patch(
        f"/api/teacher/escalations/{esc_id}/resolve",
        json={"action": "reopen"},
        headers=_headers(t_b),
    )
    assert r.status_code == 403
