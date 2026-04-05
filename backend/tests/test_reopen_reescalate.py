"""Critical bug test: reopen → re-escalate must NOT crash on UNIQUE constraint.

Scenario:
1. HS kẹt → escalate (escalation record created)
2. GV reopen (teacher_resolved=True, session=ACTIVE)
3. HS sai 4 lần nữa → re-escalate
4. MUST: upsert existing escalation, NOT INSERT new (would crash UNIQUE)
5. escalation.teacher_resolved = False (GV cần xem lại)
"""
import uuid

from app.config import settings

settings.mock_ai = True

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

client = TestClient(app)

BLUEPRINT = {
    "final_answer": "x = 1",
    "steps": [
        {
            "step": 1,
            "description": "Bước 1",
            "hint_level_1": "h1",
            "hint_level_2": "h2",
            "hint_level_3": "h3",
            "expected_result": "correct",
        }
    ],
}


def _h(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_reopen_then_reescalate_does_not_crash():
    # Setup teacher + class + assignment + exercise
    t_email = f"t-{uuid.uuid4().hex[:8]}@demo.com"
    tr = client.post(
        "/api/auth/teacher/register",
        json={"name": "T", "email": t_email, "password": "abc123"},
    )
    t_token = tr.json()["access_token"]

    cr = client.post("/api/classes/", json={"name": "C"}, headers=_h(t_token))
    class_id = cr.json()["id"]
    class_code = cr.json()["class_code"]

    ar = client.post(
        "/api/assignments/",
        json={"title": "A", "class_id": class_id},
        headers=_h(t_token),
    )
    a_id = ar.json()["id"]

    er = client.post(
        f"/api/assignments/{a_id}/exercises/",
        json={
            "content_text": "Bài",
            "exercise_type": "solve_equation",
            "difficulty": 1,
            "solution_blueprint": BLUEPRINT,
        },
        headers=_h(t_token),
    )
    ex_id = er.json()["id"]

    # Student joins
    sj = client.post(
        "/api/auth/student/join",
        json={
            "class_code": class_code,
            "display_name": f"HS-{uuid.uuid4().hex[:6]}",
        },
    )
    s_token = sj.json()["access_token"]

    # --- Round 1: student gets stuck → escalate ---
    start1 = client.post(
        "/api/student/chat/start",
        json={"exercise_id": ex_id},
        headers=_h(s_token),
    )
    sid = start1.json()["session_id"]
    for _ in range(4):
        client.post(
            f"/api/student/chat/{sid}/message",
            json={"message_text": "sai"},
            headers=_h(s_token),
        )
    # Find escalation
    esc_list_1 = client.get(
        "/api/teacher/escalations?resolved=false", headers=_h(t_token)
    )
    assert esc_list_1.json()["total_unresolved"] >= 1
    esc_id = esc_list_1.json()["escalations"][0]["id"]

    # --- Teacher reopens ---
    reopen = client.patch(
        f"/api/teacher/escalations/{esc_id}/resolve",
        json={"action": "reopen"},
        headers=_h(t_token),
    )
    assert reopen.status_code == 200
    assert reopen.json()["session_status"] == "active"

    # --- Round 2: student gets stuck AGAIN → must re-escalate (upsert) ---
    for _ in range(4):
        r = client.post(
            f"/api/student/chat/{sid}/message",
            json={"message_text": "sai lần 2"},
            headers=_h(s_token),
        )
    # Should NOT have crashed with 500
    assert r.status_code == 200, r.text
    assert r.json()["is_escalated"] is True

    # Escalation should exist, teacher_resolved=False again
    esc_list_2 = client.get(
        "/api/teacher/escalations?resolved=false", headers=_h(t_token)
    )
    assert esc_list_2.status_code == 200
    # Same escalation id (UPDATED, not new INSERT)
    ids = [e["id"] for e in esc_list_2.json()["escalations"]]
    assert esc_id in ids
    target = next(e for e in esc_list_2.json()["escalations"] if e["id"] == esc_id)
    assert target["teacher_resolved"] is False
