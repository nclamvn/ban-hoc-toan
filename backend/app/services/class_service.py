"""Business logic cho Class: code generation + ownership checks."""
import secrets
import string

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Class, Teacher

CHARSET = string.ascii_uppercase + string.digits  # A-Z0-9


async def generate_unique_class_code(db: AsyncSession) -> str:
    """Generate 6-char [A-Z0-9] unique class code. Retry on collision (extremely rare)."""
    for _ in range(10):
        code = "".join(secrets.choice(CHARSET) for _ in range(6))
        existing = await db.execute(
            select(Class).where(Class.class_code == code)
        )
        if not existing.scalar_one_or_none():
            return code
    raise ValueError("Failed to generate unique class code after 10 retries")


async def verify_class_ownership(
    class_id: int, teacher: Teacher, db: AsyncSession
) -> Class:
    """Return Class if teacher owns it, else raise 403/404."""
    classroom = await db.get(Class, class_id)
    if classroom is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Lớp không tồn tại"
        )
    if classroom.teacher_id != teacher.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Không có quyền truy cập lớp này",
        )
    return classroom
