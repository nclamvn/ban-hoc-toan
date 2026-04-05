"""Integration tests for auth endpoints.

These tests hit a real database via the backend service's DATABASE_URL.
Run inside docker: `docker compose exec backend pytest tests/test_auth.py`
"""
import uuid

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _unique_email() -> str:
    return f"test-{uuid.uuid4().hex[:8]}@demo.com"


def test_teacher_register_success():
    email = _unique_email()
    r = client.post(
        "/api/auth/teacher/register",
        json={"name": "Test Teacher", "email": email, "password": "abc123"},
    )
    assert r.status_code == 200
    body = r.json()
    assert "access_token" in body
    assert body["role"] == "teacher"
    assert body["user"]["name"] == "Test Teacher"
    assert body["user"]["email"] == email


def test_teacher_register_duplicate_email():
    email = _unique_email()
    payload = {"name": "Dup", "email": email, "password": "abc123"}
    r1 = client.post("/api/auth/teacher/register", json=payload)
    assert r1.status_code == 200
    r2 = client.post("/api/auth/teacher/register", json=payload)
    assert r2.status_code == 409


def test_teacher_login_success():
    email = _unique_email()
    client.post(
        "/api/auth/teacher/register",
        json={"name": "LoginTest", "email": email, "password": "abc123"},
    )
    r = client.post(
        "/api/auth/teacher/login", json={"email": email, "password": "abc123"}
    )
    assert r.status_code == 200
    assert "access_token" in r.json()


def test_teacher_login_wrong_password():
    email = _unique_email()
    client.post(
        "/api/auth/teacher/register",
        json={"name": "WrongPw", "email": email, "password": "abc123"},
    )
    r = client.post(
        "/api/auth/teacher/login", json={"email": email, "password": "wrong"}
    )
    assert r.status_code == 401


def test_student_join_success():
    # Relies on seed data: class_code ABC123
    r = client.post(
        "/api/auth/student/join",
        json={"class_code": "ABC123", "display_name": "Tuấn"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["role"] == "student"
    assert body["user"]["class_name"] == "Lớp 10A1"


def test_student_join_invalid_class_code():
    r = client.post(
        "/api/auth/student/join",
        json={"class_code": "ZZZZZZ", "display_name": "Tuấn"},
    )
    assert r.status_code == 404
    assert "Mã lớp không tồn tại" in r.json()["detail"]


def test_student_rejoin_same_name():
    name = f"Test_{uuid.uuid4().hex[:6]}"
    r1 = client.post(
        "/api/auth/student/join",
        json={"class_code": "ABC123", "display_name": name},
    )
    r2 = client.post(
        "/api/auth/student/join",
        json={"class_code": "ABC123", "display_name": name},
    )
    assert r1.status_code == 200 and r2.status_code == 200
    assert r1.json()["user"]["id"] == r2.json()["user"]["id"]


def test_class_code_invalid_format():
    r = client.post(
        "/api/auth/student/join",
        json={"class_code": "abc", "display_name": "X"},
    )
    assert r.status_code == 422
