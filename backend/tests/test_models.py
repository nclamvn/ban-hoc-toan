"""Smoke tests: models import, table names, relationships wired correctly."""
from app.models import (
    Assignment,
    Base,
    ChatMessage,
    ChatSession,
    Class,
    Escalation,
    Exercise,
    ExerciseType,
    MessageRole,
    SessionStatus,
    SolutionBlueprint,
    SolutionCreatedBy,
    Student,
    Teacher,
)


def test_all_models_importable():
    # If import succeeds, this test passes
    assert Base is not None


def test_table_names():
    assert Teacher.__tablename__ == "teachers"
    assert Class.__tablename__ == "classes"
    assert Student.__tablename__ == "students"
    assert Assignment.__tablename__ == "assignments"
    assert Exercise.__tablename__ == "exercises"
    assert SolutionBlueprint.__tablename__ == "solution_blueprints"
    assert ChatSession.__tablename__ == "chat_sessions"
    assert ChatMessage.__tablename__ == "chat_messages"
    assert Escalation.__tablename__ == "escalations"


def test_metadata_has_all_tables():
    table_names = set(Base.metadata.tables.keys())
    expected = {
        "teachers",
        "classes",
        "students",
        "assignments",
        "exercises",
        "solution_blueprints",
        "chat_sessions",
        "chat_messages",
        "escalations",
    }
    assert expected.issubset(table_names)


def test_relationships_defined():
    # Teacher → classes
    assert "classes" in Teacher.__mapper__.relationships
    # Class → teacher, students, assignments
    assert "teacher" in Class.__mapper__.relationships
    assert "students" in Class.__mapper__.relationships
    assert "assignments" in Class.__mapper__.relationships
    # Student → classroom, chat_sessions
    assert "classroom" in Student.__mapper__.relationships
    assert "chat_sessions" in Student.__mapper__.relationships
    # Assignment → classroom, exercises
    assert "classroom" in Assignment.__mapper__.relationships
    assert "exercises" in Assignment.__mapper__.relationships
    # Exercise → assignment, solution_blueprint, chat_sessions
    assert "assignment" in Exercise.__mapper__.relationships
    assert "solution_blueprint" in Exercise.__mapper__.relationships
    assert "chat_sessions" in Exercise.__mapper__.relationships
    # SolutionBlueprint → exercise
    assert "exercise" in SolutionBlueprint.__mapper__.relationships
    # ChatSession → student, exercise, messages, escalation
    assert "student" in ChatSession.__mapper__.relationships
    assert "exercise" in ChatSession.__mapper__.relationships
    assert "messages" in ChatSession.__mapper__.relationships
    assert "escalation" in ChatSession.__mapper__.relationships
    # ChatMessage → session
    assert "session" in ChatMessage.__mapper__.relationships
    # Escalation → session, student, exercise
    assert "session" in Escalation.__mapper__.relationships


def test_enum_values():
    assert ExerciseType.SOLVE_EQUATION.value == "solve_equation"
    assert ExerciseType.WORD_PROBLEM.value == "word_problem"
    assert SolutionCreatedBy.TEACHER_MANUAL.value == "teacher_manual"
    assert SessionStatus.ACTIVE.value == "active"
    assert SessionStatus.ESCALATED.value == "escalated"
    assert MessageRole.STUDENT.value == "student"
    assert MessageRole.BOT.value == "bot"
