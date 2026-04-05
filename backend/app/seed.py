"""Seed data: 1 GV, 1 lớp, 2 HS, 1 bài giao, 5 bài PT bậc hai mẫu.

Chạy: python -m app.seed
"""
import asyncio
from datetime import datetime, timedelta

from sqlalchemy import select

from app.core.security import hash_password
from app.database import AsyncSessionLocal
from app.models import (
    Assignment,
    Class,
    Exercise,
    ExerciseType,
    SolutionBlueprint,
    SolutionCreatedBy,
    Student,
    Teacher,
)

# ============================================================================
# 5 BÀI PT BẬC HAI — SOLUTION BLUEPRINTS
# ============================================================================

EXERCISE_1 = {
    "content_text": "Giải phương trình: x² - 5x + 6 = 0",
    "exercise_type": ExerciseType.SOLVE_EQUATION,
    "difficulty": 1,
    "final_answer": "x₁ = 2, x₂ = 3",
    "steps": [
        {
            "step": 1,
            "description": "Xác định a, b, c",
            "hint_level_1": "PT bậc hai có dạng ax² + bx + c = 0. Bạn thử tìm a, b, c xem?",
            "hint_level_2": "So sánh x² - 5x + 6 = 0 với ax² + bx + c = 0. Vậy a = ?, b = ?, c = ?",
            "hint_level_3": "a = 1, b = -5, c = 6. Đúng chưa nè?",
            "expected_result": "a=1, b=-5, c=6",
        },
        {
            "step": 2,
            "description": "Tính delta",
            "hint_level_1": "Bạn còn nhớ công thức tính delta không? Xem trang 43 nha",
            "hint_level_2": "Δ = b² - 4ac. Thử thay a=1, b=-5, c=6 vào xem?",
            "hint_level_3": "Δ = (-5)² - 4(1)(6) = 25 - 24 = 1. Bạn tính ra bao nhiêu?",
            "expected_result": "1",
        },
        {
            "step": 3,
            "description": "Tìm x₁ và x₂",
            "hint_level_1": "Delta > 0 nghĩa là PT có 2 nghiệm phân biệt. Công thức nghiệm là gì nhỉ?",
            "hint_level_2": "x = (-b ± √Δ) / 2a. Thay b=-5, Δ=1, a=1 vào thử xem?",
            "hint_level_3": "x = (5 ± 1) / 2. Vậy x₁ = (5+1)/2 = ?, x₂ = (5-1)/2 = ?",
            "expected_result": "x₁=3, x₂=2",
        },
    ],
}

EXERCISE_2 = {
    "content_text": "Giải phương trình: 2x² - 8x + 6 = 0",
    "exercise_type": ExerciseType.SOLVE_EQUATION,
    "difficulty": 2,
    "final_answer": "x₁ = 1, x₂ = 3",
    "steps": [
        {
            "step": 1,
            "description": "Chia cả hai vế cho a để đơn giản",
            "hint_level_1": "Hệ số a = 2 hơi to, bạn có cách nào đưa về dạng đơn giản hơn không?",
            "hint_level_2": "Chia cả hai vế cho 2 xem có dễ không: (2x² - 8x + 6)/2 = 0",
            "hint_level_3": "Ok mình giúp: 2x² - 8x + 6 = 0 ⟹ x² - 4x + 3 = 0. Bạn thấy chưa?",
            "expected_result": "x² - 4x + 3 = 0",
        },
        {
            "step": 2,
            "description": "Xác định a, b, c của PT mới",
            "hint_level_1": "Giờ PT đã ở dạng chuẩn rồi, bạn tìm a, b, c nha",
            "hint_level_2": "x² - 4x + 3 = 0, so với ax² + bx + c = 0, a=?, b=?, c=?",
            "hint_level_3": "a = 1, b = -4, c = 3. Đúng chưa?",
            "expected_result": "a=1, b=-4, c=3",
        },
        {
            "step": 3,
            "description": "Tính delta",
            "hint_level_1": "Áp dụng công thức Δ = b² - 4ac nha",
            "hint_level_2": "Δ = (-4)² - 4(1)(3) = ? - ? = ?",
            "hint_level_3": "Δ = 16 - 12 = 4. Bạn tính đúng chưa?",
            "expected_result": "4",
        },
        {
            "step": 4,
            "description": "Tìm nghiệm",
            "hint_level_1": "Δ = 4 > 0 nên có 2 nghiệm phân biệt. Dùng công thức nghiệm đi",
            "hint_level_2": "x = (-b ± √Δ) / 2a = (4 ± 2) / 2. Tính x₁, x₂ xem?",
            "hint_level_3": "x₁ = (4+2)/2 = 3, x₂ = (4-2)/2 = 1. Khớp chưa?",
            "expected_result": "x₁=3, x₂=1",
        },
    ],
}

EXERCISE_3 = {
    "content_text": "Giải phương trình: x² + 4x + 4 = 0",
    "exercise_type": ExerciseType.SOLVE_EQUATION,
    "difficulty": 2,
    "final_answer": "x = -2 (nghiệm kép)",
    "steps": [
        {
            "step": 1,
            "description": "Xác định a, b, c",
            "hint_level_1": "PT đã ở dạng chuẩn, bạn tìm a, b, c nhé",
            "hint_level_2": "x² + 4x + 4 = 0, a=?, b=?, c=?",
            "hint_level_3": "a = 1, b = 4, c = 4. Ok chưa?",
            "expected_result": "a=1, b=4, c=4",
        },
        {
            "step": 2,
            "description": "Tính delta",
            "hint_level_1": "Delta = b² - 4ac, bạn thay số vào đi",
            "hint_level_2": "Δ = 4² - 4(1)(4) = ?",
            "hint_level_3": "Δ = 16 - 16 = 0. Bạn thấy gì đặc biệt không?",
            "expected_result": "0",
        },
        {
            "step": 3,
            "description": "Kết luận nghiệm kép",
            "hint_level_1": "Δ = 0 thì PT có nghiệm gì nhỉ? Nhớ lại công thức xem",
            "hint_level_2": "Δ = 0 ⟹ nghiệm kép x = -b/(2a). Thử tính đi",
            "hint_level_3": "x = -4/(2·1) = -2. Vậy PT có nghiệm kép x = -2",
            "expected_result": "x = -2",
        },
    ],
}

EXERCISE_4 = {
    "content_text": "Giải phương trình: x² - 2x + 5 = 0",
    "exercise_type": ExerciseType.SOLVE_EQUATION,
    "difficulty": 3,
    "final_answer": "Vô nghiệm (Δ < 0)",
    "steps": [
        {
            "step": 1,
            "description": "Xác định a, b, c",
            "hint_level_1": "Bạn tìm a, b, c như thường lệ nha",
            "hint_level_2": "x² - 2x + 5 = 0, so với ax² + bx + c = 0: a=?, b=?, c=?",
            "hint_level_3": "a = 1, b = -2, c = 5. Đúng chưa?",
            "expected_result": "a=1, b=-2, c=5",
        },
        {
            "step": 2,
            "description": "Tính delta",
            "hint_level_1": "Tính delta xem nào",
            "hint_level_2": "Δ = (-2)² - 4(1)(5) = 4 - 20 = ?",
            "hint_level_3": "Δ = -16. Delta âm rồi đó, bạn nghĩ PT có nghiệm không?",
            "expected_result": "-16",
        },
        {
            "step": 3,
            "description": "Kết luận vô nghiệm",
            "hint_level_1": "Δ < 0 thì PT trên tập số thực có nghiệm không?",
            "hint_level_2": "Delta âm ⟹ không tồn tại √Δ trong ℝ ⟹ PT ...",
            "hint_level_3": "Δ = -16 < 0 nên PT vô nghiệm trên ℝ. Kết luận vậy nha",
            "expected_result": "Vô nghiệm",
        },
    ],
}

EXERCISE_5 = {
    "content_text": "Một mảnh vườn hình chữ nhật có chu vi 20m, diện tích 24m². Tìm kích thước mảnh vườn.",
    "exercise_type": ExerciseType.WORD_PROBLEM,
    "difficulty": 4,
    "final_answer": "4m × 6m",
    "steps": [
        {
            "step": 1,
            "description": "Gọi ẩn và đặt điều kiện",
            "hint_level_1": "Bạn thử gọi chiều dài là x, rồi suy ra chiều rộng theo x xem",
            "hint_level_2": "Gọi x là chiều dài (m), x > 0. Nửa chu vi = 10, nên chiều rộng = ?",
            "hint_level_3": "Gọi chiều dài là x (m, x > 0). Nửa chu vi = 20/2 = 10 nên chiều rộng = 10 - x",
            "expected_result": "x = chiều dài, 10-x = chiều rộng",
        },
        {
            "step": 2,
            "description": "Lập phương trình từ diện tích",
            "hint_level_1": "Diện tích HCN = dài × rộng. Bạn viết PT ra đi",
            "hint_level_2": "Diện tích = x · (10 - x) = 24. Khai triển xem được PT gì?",
            "hint_level_3": "x(10 - x) = 24 ⟹ 10x - x² = 24 ⟹ x² - 10x + 24 = 0",
            "expected_result": "x² - 10x + 24 = 0",
        },
        {
            "step": 3,
            "description": "Tính delta",
            "hint_level_1": "PT bậc hai quen thuộc rồi, tính delta nha",
            "hint_level_2": "a=1, b=-10, c=24. Δ = b² - 4ac = ?",
            "hint_level_3": "Δ = 100 - 96 = 4. Bạn ra kết quả này chưa?",
            "expected_result": "4",
        },
        {
            "step": 4,
            "description": "Tìm nghiệm",
            "hint_level_1": "Δ > 0 nên có 2 nghiệm, áp dụng công thức đi",
            "hint_level_2": "x = (10 ± 2) / 2. Vậy x₁ = ?, x₂ = ?",
            "hint_level_3": "x₁ = 6, x₂ = 4. Cả hai đều > 0 nên thoả điều kiện",
            "expected_result": "x=6 hoặc x=4",
        },
        {
            "step": 5,
            "description": "Kết luận kích thước",
            "hint_level_1": "Bây giờ kết luận chiều dài, chiều rộng thôi",
            "hint_level_2": "Nếu chiều dài là 6 thì rộng = 10-6 = 4. Ngược lại cũng vậy. Kích thước?",
            "hint_level_3": "Mảnh vườn có kích thước 6m × 4m (hoặc 4m × 6m)",
            "expected_result": "4m × 6m",
        },
    ],
}

ALL_EXERCISES = [EXERCISE_1, EXERCISE_2, EXERCISE_3, EXERCISE_4, EXERCISE_5]


async def seed():
    async with AsyncSessionLocal() as db:
        # Skip nếu đã seed
        existing = await db.execute(
            select(Teacher).where(Teacher.email == "huong@demo.com")
        )
        if existing.scalar_one_or_none():
            print("[seed] Data already exists, skipping.")
            return

        # 1 Teacher
        teacher = Teacher(
            name="Cô Hương",
            email="huong@demo.com",
            password_hash=hash_password("demo123"),
        )
        db.add(teacher)
        await db.flush()

        # 1 Class
        classroom = Class(
            name="Lớp 10A1", class_code="ABC123", teacher_id=teacher.id
        )
        db.add(classroom)
        await db.flush()

        # 2 Students
        db.add_all([
            Student(display_name="Minh", class_id=classroom.id),
            Student(display_name="Lan", class_id=classroom.id),
        ])

        # 1 Assignment
        assignment = Assignment(
            title="Bài tập: Phương trình bậc hai",
            description="Giải các phương trình bậc hai sau",
            class_id=classroom.id,
            deadline=datetime.utcnow() + timedelta(days=7),
        )
        db.add(assignment)
        await db.flush()

        # 5 Exercises + Solution Blueprints
        for ex_data in ALL_EXERCISES:
            exercise = Exercise(
                assignment_id=assignment.id,
                content_text=ex_data["content_text"],
                exercise_type=ex_data["exercise_type"],
                difficulty=ex_data["difficulty"],
            )
            db.add(exercise)
            await db.flush()

            blueprint = SolutionBlueprint(
                exercise_id=exercise.id,
                final_answer=ex_data["final_answer"],
                steps=ex_data["steps"],
                created_by=SolutionCreatedBy.TEACHER_MANUAL,
            )
            db.add(blueprint)

        await db.commit()
        print("[seed] Done: 1 teacher, 1 class, 2 students, 1 assignment, 5 exercises.")


if __name__ == "__main__":
    asyncio.run(seed())
