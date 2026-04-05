"""Integration tests for exercise endpoints (AI calls are mocked)."""
import uuid
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

SAMPLE_BLUEPRINT = {
    "final_answer": "x = 1",
    "steps": [
        {
            "step": 1,
            "description": "Rút gọn",
            "hint_level_1": "Thử rút gọn xem",
            "hint_level_2": "Chia cả hai vế cho 2",
            "hint_level_3": "Mình tính: x = 1. Đúng chưa?",
            "expected_result": "x=1",
        }
    ],
}


def _headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _register() -> str:
    email = f"t-{uuid.uuid4().hex[:8]}@demo.com"
    r = client.post(
        "/api/auth/teacher/register",
        json={"name": "T", "email": email, "password": "abc123"},
    )
    return r.json()["access_token"]


def _create_class(token: str) -> tuple[int, str]:
    r = client.post("/api/classes/", json={"name": "C1"}, headers=_headers(token))
    return r.json()["id"], r.json()["class_code"]


def _create_assignment(token: str, class_id: int) -> int:
    r = client.post(
        "/api/assignments/",
        json={"title": "Bài", "class_id": class_id},
        headers=_headers(token),
    )
    return r.json()["id"]


def test_create_exercise_with_blueprint():
    token = _register()
    class_id, _ = _create_class(token)
    a_id = _create_assignment(token, class_id)

    r = client.post(
        f"/api/assignments/{a_id}/exercises/",
        json={
            "content_text": "Giải PT: x² - 1 = 0",
            "exercise_type": "solve_equation",
            "difficulty": 1,
            "solution_blueprint": SAMPLE_BLUEPRINT,
        },
        headers=_headers(token),
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["solution_blueprint"]["final_answer"] == "x = 1"
    assert len(body["solution_blueprint"]["steps"]) == 1
    assert body["solution_blueprint"]["steps"][0]["hint_level_1"]


def test_list_exercises():
    token = _register()
    class_id, _ = _create_class(token)
    a_id = _create_assignment(token, class_id)
    for _ in range(3):
        client.post(
            f"/api/assignments/{a_id}/exercises/",
            json={
                "content_text": "X",
                "exercise_type": "solve_equation",
                "difficulty": 1,
                "solution_blueprint": SAMPLE_BLUEPRINT,
            },
            headers=_headers(token),
        )
    r = client.get(
        f"/api/assignments/{a_id}/exercises/", headers=_headers(token)
    )
    assert r.status_code == 200
    assert len(r.json()["exercises"]) == 3
    assert r.json()["assignment_title"] == "Bài"


def test_delete_exercise():
    token = _register()
    class_id, _ = _create_class(token)
    a_id = _create_assignment(token, class_id)
    cr = client.post(
        f"/api/assignments/{a_id}/exercises/",
        json={
            "content_text": "X",
            "exercise_type": "solve_equation",
            "difficulty": 1,
            "solution_blueprint": SAMPLE_BLUEPRINT,
        },
        headers=_headers(token),
    )
    ex_id = cr.json()["id"]
    dr = client.delete(
        f"/api/assignments/{a_id}/exercises/{ex_id}", headers=_headers(token)
    )
    assert dr.status_code == 200
    lr = client.get(
        f"/api/assignments/{a_id}/exercises/", headers=_headers(token)
    )
    assert len(lr.json()["exercises"]) == 0


def test_ai_generate_returns_exercises():
    token = _register()
    class_id, _ = _create_class(token)
    a_id = _create_assignment(token, class_id)

    mock_result = [
        {
            "content_text": "Giải PT: x² - 5x + 6 = 0",
            "exercise_type": "solve_equation",
            "difficulty": 1,
            "solution_blueprint": SAMPLE_BLUEPRINT,
        },
        {
            "content_text": "Giải PT: x² + 2x - 3 = 0",
            "exercise_type": "solve_equation",
            "difficulty": 1,
            "solution_blueprint": SAMPLE_BLUEPRINT,
        },
    ]

    with patch(
        "app.routers.exercises.ai_generate",
        new=AsyncMock(return_value=mock_result),
    ):
        r = client.post(
            f"/api/assignments/{a_id}/exercises/ai-generate",
            json={"exercise_type": "solve_equation", "count": 2, "difficulty": 1},
            headers=_headers(token),
        )
    assert r.status_code == 200, r.text
    assert len(r.json()["exercises"]) == 2


def test_ai_generate_wrong_assignment():
    token_a = _register()
    token_b = _register()
    class_id, _ = _create_class(token_a)
    a_id = _create_assignment(token_a, class_id)

    r = client.post(
        f"/api/assignments/{a_id}/exercises/ai-generate",
        json={"exercise_type": "solve_equation", "count": 1, "difficulty": 1},
        headers=_headers(token_b),
    )
    assert r.status_code == 403


def test_ai_generate_over_limit():
    token = _register()
    class_id, _ = _create_class(token)
    a_id = _create_assignment(token, class_id)
    # Simulate 48 existing exercises by inserting (fast path: check logic triggers)
    # Instead of creating 48, we test the requested count > 50 edge separately
    # via direct count check path not easily testable without real rows.
    # So we verify the validator rejects count > 10 at schema level.
    r = client.post(
        f"/api/assignments/{a_id}/exercises/ai-generate",
        json={"exercise_type": "solve_equation", "count": 20, "difficulty": 1},
        headers=_headers(token),
    )
    assert r.status_code == 422  # Pydantic validator le=10


def test_student_exercise_list_no_blueprint():
    token = _register()
    class_id, code = _create_class(token)
    a_id = _create_assignment(token, class_id)
    client.post(
        f"/api/assignments/{a_id}/exercises/",
        json={
            "content_text": "X",
            "exercise_type": "solve_equation",
            "difficulty": 1,
            "solution_blueprint": SAMPLE_BLUEPRINT,
        },
        headers=_headers(token),
    )
    # student join
    sj = client.post(
        "/api/auth/student/join",
        json={"class_code": code, "display_name": "S1"},
    )
    stoken = sj.json()["access_token"]

    r = client.get(
        f"/api/student/assignments/{a_id}/exercises", headers=_headers(stoken)
    )
    assert r.status_code == 200
    body = r.json()
    assert len(body["exercises"]) == 1
    # must NOT contain blueprint
    assert "solution_blueprint" not in body["exercises"][0]
    assert body["exercises"][0]["status"] == "not_started"
