"""Integration tests for assignment endpoints."""
import uuid

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _register_teacher() -> str:
    email = f"teacher-{uuid.uuid4().hex[:8]}@demo.com"
    r = client.post(
        "/api/auth/teacher/register",
        json={"name": "T", "email": email, "password": "abc123"},
    )
    return r.json()["access_token"]


def _headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _create_class(token: str, name: str = "Lớp") -> tuple[int, str]:
    r = client.post("/api/classes/", json={"name": name}, headers=_headers(token))
    return r.json()["id"], r.json()["class_code"]


def test_create_assignment():
    token = _register_teacher()
    class_id, _ = _create_class(token, "Lớp 10A1")
    r = client.post(
        "/api/assignments/",
        json={"title": "PT bậc hai", "class_id": class_id},
        headers=_headers(token),
    )
    assert r.status_code == 200
    body = r.json()
    assert body["exercise_count"] == 0
    assert body["class_name"] == "Lớp 10A1"
    assert body["title"] == "PT bậc hai"


def test_create_assignment_wrong_class():
    token_a = _register_teacher()
    token_b = _register_teacher()
    class_id, _ = _create_class(token_a)
    r = client.post(
        "/api/assignments/",
        json={"title": "X", "class_id": class_id},
        headers=_headers(token_b),
    )
    assert r.status_code == 403


def test_list_assignments_filter_class():
    token = _register_teacher()
    c1, _ = _create_class(token, "Lớp 1")
    c2, _ = _create_class(token, "Lớp 2")
    client.post(
        "/api/assignments/",
        json={"title": "A1", "class_id": c1},
        headers=_headers(token),
    )
    client.post(
        "/api/assignments/",
        json={"title": "A2", "class_id": c1},
        headers=_headers(token),
    )
    client.post(
        "/api/assignments/",
        json={"title": "B1", "class_id": c2},
        headers=_headers(token),
    )

    r = client.get(
        f"/api/assignments/?class_id={c1}", headers=_headers(token)
    )
    assert r.status_code == 200
    assert len(r.json()["assignments"]) == 2


def test_student_list_assignments():
    token = _register_teacher()
    class_id, class_code = _create_class(token, "Lớp S1")
    client.post(
        "/api/assignments/",
        json={"title": "Bài 1", "class_id": class_id},
        headers=_headers(token),
    )

    # student join
    rj = client.post(
        "/api/auth/student/join",
        json={"class_code": class_code, "display_name": "Minh"},
    )
    student_token = rj.json()["access_token"]

    rs = client.get(
        "/api/student/assignments", headers=_headers(student_token)
    )
    assert rs.status_code == 200
    assignments = rs.json()["assignments"]
    assert len(assignments) == 1
    assert assignments[0]["title"] == "Bài 1"
    assert assignments[0]["completed_count"] == 0
    assert assignments[0]["exercise_count"] == 0
