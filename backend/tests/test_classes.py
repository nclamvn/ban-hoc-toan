"""Integration tests for class management endpoints."""
import re
import uuid

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _register_teacher(name: str = "Test GV") -> tuple[str, dict]:
    email = f"teacher-{uuid.uuid4().hex[:8]}@demo.com"
    r = client.post(
        "/api/auth/teacher/register",
        json={"name": name, "email": email, "password": "abc123"},
    )
    assert r.status_code == 200
    body = r.json()
    return body["access_token"], body["user"]


def _auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_create_class():
    token, _ = _register_teacher()
    r = client.post(
        "/api/classes/",
        json={"name": "Lớp 10A3"},
        headers=_auth_headers(token),
    )
    assert r.status_code == 200
    body = r.json()
    assert re.match(r"^[A-Z0-9]{6}$", body["class_code"])
    assert body["student_count"] == 0
    assert body["name"] == "Lớp 10A3"


def test_create_class_unauthorized():
    r = client.post("/api/classes/", json={"name": "X"})
    assert r.status_code == 401


def test_list_classes_only_mine():
    token_a, _ = _register_teacher("GV A")
    token_b, _ = _register_teacher("GV B")
    client.post("/api/classes/", json={"name": "A-1"}, headers=_auth_headers(token_a))
    client.post("/api/classes/", json={"name": "A-2"}, headers=_auth_headers(token_a))
    client.post("/api/classes/", json={"name": "B-1"}, headers=_auth_headers(token_b))

    r = client.get("/api/classes/", headers=_auth_headers(token_a))
    assert r.status_code == 200
    names = [c["name"] for c in r.json()["classes"]]
    assert "A-1" in names and "A-2" in names
    assert "B-1" not in names


def test_list_students_wrong_teacher():
    token_a, _ = _register_teacher()
    token_b, _ = _register_teacher()
    r = client.post(
        "/api/classes/", json={"name": "A's class"}, headers=_auth_headers(token_a)
    )
    class_id = r.json()["id"]

    r2 = client.get(
        f"/api/classes/{class_id}/students", headers=_auth_headers(token_b)
    )
    assert r2.status_code == 403


def test_list_students_in_class():
    token, _ = _register_teacher()
    r = client.post(
        "/api/classes/", json={"name": "Lớp XYZ"}, headers=_auth_headers(token)
    )
    class_id = r.json()["id"]
    class_code = r.json()["class_code"]

    # 2 students join
    client.post(
        "/api/auth/student/join",
        json={"class_code": class_code, "display_name": "Minh"},
    )
    client.post(
        "/api/auth/student/join",
        json={"class_code": class_code, "display_name": "Lan"},
    )

    r2 = client.get(
        f"/api/classes/{class_id}/students", headers=_auth_headers(token)
    )
    assert r2.status_code == 200
    names = [s["display_name"] for s in r2.json()]
    assert names == ["Lan", "Minh"]  # sorted ASC
