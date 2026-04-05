"""Business logic for Assignment + Exercise ownership checks."""
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Assignment, Class, Teacher


async def verify_assignment_ownership(
    assignment_id: int, teacher: Teacher, db: AsyncSession
) -> tuple[Assignment, Class]:
    """
    Verify teacher owns the assignment (assignment → class → teacher).
    Returns (assignment, classroom). Raises 404/403 otherwise.
    """
    assignment = await db.get(Assignment, assignment_id)
    if assignment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Bài giao không tồn tại"
        )
    classroom = await db.get(Class, assignment.class_id)
    if classroom is None or classroom.teacher_id != teacher.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Không có quyền truy cập bài giao này",
        )
    return assignment, classroom


def autofill_hints(step: dict) -> dict:
    """Fill in default hints for empty fields (teacher manual entry friction reducer)."""
    description = step.get("description", "")
    expected = step.get("expected_result", "")
    step_num = step.get("step", 0)
    if not step.get("hint_level_1"):
        step["hint_level_1"] = f"Thử nhìn lại bước {step_num} xem nào"
    if not step.get("hint_level_2"):
        step["hint_level_2"] = description or "Làm theo hướng dẫn của bước này nha"
    if not step.get("hint_level_3"):
        step["hint_level_3"] = (
            f"Kết quả bước này là {expected}. Bạn thử tính lại xem?"
            if expected
            else "Mình gợi ý: làm theo bước mô tả rồi so kết quả nhé"
        )
    return step
