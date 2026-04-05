"""initial_schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-04-05 00:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # teachers
    op.create_table(
        "teachers",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_teachers_email", "teachers", ["email"], unique=True)

    # classes
    op.create_table(
        "classes",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("class_code", sa.String(length=6), nullable=False),
        sa.Column("teacher_id", sa.Integer(), sa.ForeignKey("teachers.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_classes_class_code", "classes", ["class_code"], unique=True)

    # students
    op.create_table(
        "students",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("display_name", sa.String(length=100), nullable=False),
        sa.Column("class_id", sa.Integer(), sa.ForeignKey("classes.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )

    # assignments
    op.create_table(
        "assignments",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("class_id", sa.Integer(), sa.ForeignKey("classes.id"), nullable=False),
        sa.Column("deadline", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )

    # exercises
    exercise_type_enum = postgresql.ENUM(
        "SOLVE_EQUATION", "FIND_ROOTS", "WORD_PROBLEM",
        name="exercisetype", create_type=False,
    )
    postgresql.ENUM(
        "SOLVE_EQUATION", "FIND_ROOTS", "WORD_PROBLEM", name="exercisetype"
    ).create(op.get_bind(), checkfirst=True)

    op.create_table(
        "exercises",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("assignment_id", sa.Integer(), sa.ForeignKey("assignments.id"), nullable=False),
        sa.Column("content_text", sa.Text(), nullable=False),
        sa.Column("content_image_url", sa.String(length=500), nullable=True),
        sa.Column("exercise_type", exercise_type_enum, nullable=False),
        sa.Column("difficulty", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )

    # solution_blueprints
    solution_created_by_enum = postgresql.ENUM(
        "TEACHER_MANUAL", "AI_GENERATED", "AI_ASSISTED",
        name="solutioncreatedby", create_type=False,
    )
    postgresql.ENUM(
        "TEACHER_MANUAL", "AI_GENERATED", "AI_ASSISTED", name="solutioncreatedby"
    ).create(op.get_bind(), checkfirst=True)

    op.create_table(
        "solution_blueprints",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("exercise_id", sa.Integer(), sa.ForeignKey("exercises.id"), nullable=False),
        sa.Column("final_answer", sa.String(length=500), nullable=False),
        sa.Column("steps", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_by", solution_created_by_enum, nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("exercise_id"),
    )

    # chat_sessions
    session_status_enum = postgresql.ENUM(
        "ACTIVE", "COMPLETED", "ESCALATED",
        name="sessionstatus", create_type=False,
    )
    postgresql.ENUM(
        "ACTIVE", "COMPLETED", "ESCALATED", name="sessionstatus"
    ).create(op.get_bind(), checkfirst=True)

    op.create_table(
        "chat_sessions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("student_id", sa.Integer(), sa.ForeignKey("students.id"), nullable=False),
        sa.Column("exercise_id", sa.Integer(), sa.ForeignKey("exercises.id"), nullable=False),
        sa.Column("status", session_status_enum, nullable=False),
        sa.Column("current_hint_level", sa.Integer(), nullable=False),
        sa.Column("current_step", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )

    # chat_messages
    message_role_enum = postgresql.ENUM(
        "STUDENT", "BOT", name="messagerole", create_type=False,
    )
    postgresql.ENUM("STUDENT", "BOT", name="messagerole").create(
        op.get_bind(), checkfirst=True
    )

    op.create_table(
        "chat_messages",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("session_id", sa.Integer(), sa.ForeignKey("chat_sessions.id"), nullable=False),
        sa.Column("role", message_role_enum, nullable=False),
        sa.Column("content_text", sa.Text(), nullable=False),
        sa.Column("content_image_url", sa.String(length=500), nullable=True),
        sa.Column("hint_level_used", sa.Integer(), nullable=True),
        sa.Column("step_reference", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )

    # escalations
    op.create_table(
        "escalations",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("session_id", sa.Integer(), sa.ForeignKey("chat_sessions.id"), nullable=False),
        sa.Column("student_id", sa.Integer(), sa.ForeignKey("students.id"), nullable=False),
        sa.Column("exercise_id", sa.Integer(), sa.ForeignKey("exercises.id"), nullable=False),
        sa.Column("stuck_at_step", sa.Integer(), nullable=False),
        sa.Column("hint_levels_exhausted", sa.Integer(), nullable=False),
        sa.Column("teacher_notified", sa.Boolean(), nullable=False),
        sa.Column("teacher_resolved", sa.Boolean(), nullable=False),
        sa.Column("resolved_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("session_id"),
    )


def downgrade() -> None:
    op.drop_table("escalations")
    op.drop_table("chat_messages")
    op.drop_table("chat_sessions")
    op.drop_table("solution_blueprints")
    op.drop_table("exercises")
    op.drop_table("assignments")
    op.drop_table("students")
    op.drop_index("ix_classes_class_code", table_name="classes")
    op.drop_table("classes")
    op.drop_index("ix_teachers_email", table_name="teachers")
    op.drop_table("teachers")

    sa.Enum(name="messagerole").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="sessionstatus").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="solutioncreatedby").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="exercisetype").drop(op.get_bind(), checkfirst=True)
