"""
End-to-End Test: Full MVP flow.
Runs with MOCK_AI=True — no external API required.

Flow: register → class → assignment → exercise → join → chat →
      correct → wrong → escalate → view → reopen → chat → complete
"""
import uuid

from app.config import settings

settings.mock_ai = True

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

client = TestClient(app)

BLUEPRINT = {
    "final_answer": "x₁ = 2, x₂ = -2",
    "steps": [
        {
            "step": 1,
            "description": "Phân tích thành nhân tử",
            "hint_level_1": "Đây là dạng gì nhỉ?",
            "hint_level_2": "Dạng a² - b² = (a-b)(a+b)",
            "hint_level_3": "x² - 4 = (x-2)(x+2)",
            "expected_result": "(x-2)(x+2)=0",
        },
        {
            "step": 2,
            "description": "Tìm x",
            "hint_level_1": "Tích bằng 0 thì sao?",
            "hint_level_2": "x-2=0 hoặc x+2=0",
            "hint_level_3": "x=2 hoặc x=-2",
            "expected_result": "x=2, x=-2",
        },
    ],
}


def _h(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_full_mvp_flow():
    # 1. GV register
    t_email = f"e2e-teacher-{uuid.uuid4().hex[:8]}@demo.com"
    reg = client.post(
        "/api/auth/teacher/register",
        json={"name": "Thầy E2E", "email": t_email, "password": "test123"},
    )
    assert reg.status_code == 200, reg.text
    t_token = reg.json()["access_token"]

    # 2. GV tạo lớp
    cls = client.post(
        "/api/classes/", json={"name": "10A-E2E"}, headers=_h(t_token)
    )
    assert cls.status_code == 200
    class_code = cls.json()["class_code"]
    class_id = cls.json()["id"]
    assert len(class_code) == 6

    # 3. GV tạo assignment
    asn = client.post(
        "/api/assignments/",
        json={"title": "E2E Assignment", "class_id": class_id},
        headers=_h(t_token),
    )
    assert asn.status_code == 200
    assignment_id = asn.json()["id"]

    # 4. GV tạo exercise
    ex = client.post(
        f"/api/assignments/{assignment_id}/exercises/",
        json={
            "content_text": "Giải PT: x² - 4 = 0",
            "exercise_type": "solve_equation",
            "difficulty": 1,
            "solution_blueprint": BLUEPRINT,
        },
        headers=_h(t_token),
    )
    assert ex.status_code == 200
    exercise_id = ex.json()["id"]

    # 5. HS join
    join = client.post(
        "/api/auth/student/join",
        json={"class_code": class_code, "display_name": "HS E2E"},
    )
    assert join.status_code == 200
    s_token = join.json()["access_token"]

    # 6. HS xem assignments
    asns = client.get("/api/student/assignments", headers=_h(s_token))
    assert asns.status_code == 200
    assert len(asns.json()["assignments"]) >= 1

    # 7. HS start chat
    start = client.post(
        "/api/student/chat/start",
        json={"exercise_id": exercise_id},
        headers=_h(s_token),
    )
    assert start.status_code == 200
    session_id = start.json()["session_id"]
    assert start.json()["current_step"] == 1
    assert start.json()["total_steps"] == 2

    # 8. HS đáp án đúng step 1 → advance
    msg1 = client.post(
        f"/api/student/chat/{session_id}/message",
        json={"message_text": "(x-2)(x+2)=0"},
        headers=_h(s_token),
    )
    assert msg1.status_code == 200
    assert msg1.json()["is_correct"] is True
    assert msg1.json()["current_step"] == 2

    # 9. HS đáp án sai step 2
    msg2 = client.post(
        f"/api/student/chat/{session_id}/message",
        json={"message_text": "x=4"},
        headers=_h(s_token),
    )
    assert msg2.json()["is_correct"] is False
    assert msg2.json()["current_hint_level"] == 1

    # 10. HS sai 3 lần nữa → escalate
    for i in range(3):
        r = client.post(
            f"/api/student/chat/{session_id}/message",
            json={"message_text": f"wrong_{i}"},
            headers=_h(s_token),
        )
    assert r.json()["is_escalated"] is True

    # 11. GV xem escalations
    esc_list = client.get(
        "/api/teacher/escalations?resolved=false", headers=_h(t_token)
    )
    assert esc_list.status_code == 200
    assert esc_list.json()["total_unresolved"] >= 1
    escalation_id = next(
        e["id"]
        for e in esc_list.json()["escalations"]
        if e["session_id"] == session_id
    )

    # 12. GV xem chat history
    hist = client.get(
        f"/api/teacher/sessions/{session_id}/history", headers=_h(t_token)
    )
    assert hist.status_code == 200
    assert len(hist.json()["messages"]) > 0
    assert hist.json()["escalation"] is not None

    # 13. GV reopen
    reopen = client.patch(
        f"/api/teacher/escalations/{escalation_id}/resolve",
        json={"action": "reopen"},
        headers=_h(t_token),
    )
    assert reopen.status_code == 200
    assert reopen.json()["session_status"] == "active"

    # 14. HS chat tiếp — gửi đáp án đúng
    msg_final = client.post(
        f"/api/student/chat/{session_id}/message",
        json={"message_text": "x=2, x=-2"},
        headers=_h(s_token),
    )
    assert msg_final.status_code == 200, msg_final.text
    assert msg_final.json()["is_correct"] is True
    assert msg_final.json()["is_completed"] is True

    # 15. Verify completed
    final = client.get(
        f"/api/student/chat/{session_id}/history", headers=_h(t_token)
    )
    assert final.json()["session_status"] == "completed"
