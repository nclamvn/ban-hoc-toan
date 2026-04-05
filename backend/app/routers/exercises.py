"""Exercise endpoints — teacher manages questions + AI generation."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_teacher
from app.database import get_db
from app.models import Exercise, SolutionBlueprint, SolutionCreatedBy, Teacher
from app.schemas.exercise import (
    AIGenerateRequest,
    AIGenerateResponse,
    ExerciseCreateRequest,
    ExerciseListResponse,
    ExerciseResponse,
    SolutionBlueprintSchema,
    SolutionStepSchema,
)
from app.services.ai_service import generate_exercises as ai_generate
from app.services.assignment_service import (
    autofill_hints,
    verify_assignment_ownership,
)

router = APIRouter(
    prefix="/api/assignments/{assignment_id}/exercises", tags=["exercises"]
)

MAX_EXERCISES_PER_ASSIGNMENT = 50


def _exercise_to_response(
    exercise: Exercise, blueprint: SolutionBlueprint
) -> ExerciseResponse:
    return ExerciseResponse(
        id=exercise.id,
        content_text=exercise.content_text,
        content_image_url=exercise.content_image_url,
        exercise_type=exercise.exercise_type,
        difficulty=exercise.difficulty,
        solution_blueprint=SolutionBlueprintSchema(
            final_answer=blueprint.final_answer,
            steps=[SolutionStepSchema(**s) for s in blueprint.steps],
        ),
        created_at=exercise.created_at,
    )


async def _count_exercises(assignment_id: int, db: AsyncSession) -> int:
    result = await db.execute(
        select(func.count(Exercise.id)).where(
            Exercise.assignment_id == assignment_id
        )
    )
    return result.scalar_one()


async def _create_exercise_record(
    assignment_id: int,
    body: ExerciseCreateRequest,
    db: AsyncSession,
    created_by: SolutionCreatedBy = SolutionCreatedBy.TEACHER_MANUAL,
) -> tuple[Exercise, SolutionBlueprint]:
    exercise = Exercise(
        assignment_id=assignment_id,
        content_text=body.content_text,
        exercise_type=body.exercise_type,
        difficulty=body.difficulty,
    )
    db.add(exercise)
    await db.flush()

    # Autofill hints for any empty fields
    steps = [autofill_hints(s.model_dump()) for s in body.solution_blueprint.steps]
    blueprint = SolutionBlueprint(
        exercise_id=exercise.id,
        final_answer=body.solution_blueprint.final_answer,
        steps=steps,
        created_by=created_by,
    )
    db.add(blueprint)
    return exercise, blueprint


@router.get("/", response_model=ExerciseListResponse)
async def list_exercises(
    assignment_id: int,
    teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db),
):
    assignment, _ = await verify_assignment_ownership(assignment_id, teacher, db)

    stmt = (
        select(Exercise, SolutionBlueprint)
        .join(SolutionBlueprint, SolutionBlueprint.exercise_id == Exercise.id)
        .where(Exercise.assignment_id == assignment_id)
        .order_by(Exercise.id.asc())
    )
    result = await db.execute(stmt)
    rows = result.all()

    return ExerciseListResponse(
        exercises=[_exercise_to_response(e, b) for e, b in rows],
        assignment_title=assignment.title,
        assignment_id=assignment.id,
    )


@router.post("/", response_model=ExerciseResponse)
async def create_exercise(
    assignment_id: int,
    body: ExerciseCreateRequest,
    teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db),
):
    await verify_assignment_ownership(assignment_id, teacher, db)

    current_count = await _count_exercises(assignment_id, db)
    if current_count >= MAX_EXERCISES_PER_ASSIGNMENT:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Bài giao đã vượt quá giới hạn {MAX_EXERCISES_PER_ASSIGNMENT} bài",
        )

    exercise, blueprint = await _create_exercise_record(assignment_id, body, db)
    await db.commit()
    await db.refresh(exercise)
    await db.refresh(blueprint)
    return _exercise_to_response(exercise, blueprint)


@router.delete("/{exercise_id}")
async def delete_exercise(
    assignment_id: int,
    exercise_id: int,
    teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db),
):
    await verify_assignment_ownership(assignment_id, teacher, db)

    exercise = await db.get(Exercise, exercise_id)
    if exercise is None or exercise.assignment_id != assignment_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Câu hỏi không tồn tại"
        )
    await db.delete(exercise)  # cascade deletes solution_blueprint
    await db.commit()
    return {"status": "deleted", "id": exercise_id}


@router.post("/ai-generate", response_model=AIGenerateResponse)
async def ai_generate_exercises(
    assignment_id: int,
    body: AIGenerateRequest,
    teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db),
):
    await verify_assignment_ownership(assignment_id, teacher, db)

    current_count = await _count_exercises(assignment_id, db)
    if current_count + body.count > MAX_EXERCISES_PER_ASSIGNMENT:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Hiện có {current_count} bài, thêm {body.count} sẽ "
                f"vượt quá giới hạn {MAX_EXERCISES_PER_ASSIGNMENT} bài"
            ),
        )

    raw_exercises = await ai_generate(body.exercise_type, body.count, body.difficulty)
    # Validate via Pydantic
    validated = [ExerciseCreateRequest(**ex) for ex in raw_exercises]
    return AIGenerateResponse(exercises=validated)


@router.post("/ai-generate-and-save", response_model=ExerciseListResponse)
async def ai_generate_and_save(
    assignment_id: int,
    body: AIGenerateRequest,
    teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db),
):
    assignment, _ = await verify_assignment_ownership(assignment_id, teacher, db)

    current_count = await _count_exercises(assignment_id, db)
    if current_count + body.count > MAX_EXERCISES_PER_ASSIGNMENT:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Hiện có {current_count} bài, thêm {body.count} sẽ "
                f"vượt quá giới hạn {MAX_EXERCISES_PER_ASSIGNMENT} bài"
            ),
        )

    raw_exercises = await ai_generate(body.exercise_type, body.count, body.difficulty)
    validated = [ExerciseCreateRequest(**ex) for ex in raw_exercises]

    for ex_req in validated:
        await _create_exercise_record(
            assignment_id, ex_req, db, SolutionCreatedBy.AI_GENERATED
        )
    await db.commit()

    # Return full list (including pre-existing + new)
    stmt = (
        select(Exercise, SolutionBlueprint)
        .join(SolutionBlueprint, SolutionBlueprint.exercise_id == Exercise.id)
        .where(Exercise.assignment_id == assignment_id)
        .order_by(Exercise.id.asc())
    )
    result = await db.execute(stmt)
    rows = result.all()
    return ExerciseListResponse(
        exercises=[_exercise_to_response(e, b) for e, b in rows],
        assignment_title=assignment.title,
        assignment_id=assignment.id,
    )
