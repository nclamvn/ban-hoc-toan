"""Claude API client for AI exercise generation."""
import json
import re

import httpx
from fastapi import HTTPException, status

from app.config import settings
from app.models import ExerciseType

CLAUDE_API_URL = "https://api.anthropic.com/v1/messages"
CLAUDE_MODEL = "claude-sonnet-4-20250514"
REQUEST_TIMEOUT = 30.0

_TYPE_DISPLAY: dict[ExerciseType, str] = {
    ExerciseType.SOLVE_EQUATION: "Giải phương trình bậc hai",
    ExerciseType.FIND_ROOTS: "Tìm nghiệm của phương trình bậc hai",
    ExerciseType.WORD_PROBLEM: "Bài toán thực tế (phải lập phương trình bậc hai)",
}

SYSTEM_PROMPT = """Bạn là một giáo viên Toán cấp 3 Việt Nam, chuyên soạn bài tập Phương trình bậc hai.

NHIỆM VỤ: Tạo bài tập phương trình bậc hai theo yêu cầu người dùng.

QUY TẮC ĐỘ KHÓ:
- Độ khó 1: Hệ số nguyên nhỏ (a=1, |b|≤5, |c|≤6), 2 nghiệm nguyên dương
- Độ khó 2: Hệ số nguyên (a≠1 nhưng nhỏ), có thể nghiệm kép hoặc phân số đơn giản
- Độ khó 3: Có thể vô nghiệm, nghiệm vô tỉ (√), cần đổi dấu cẩn thận
- Độ khó 4: Bài toán thực tế (diện tích, quãng đường) phải lập PT
- Độ khó 5: Bài tham số (chứa m), hoặc PT chứa phân thức → quy về PT bậc hai

QUY TẮC DẠNG BÀI:
- solve_equation: "Giải phương trình: ..."
- find_roots: "Tìm nghiệm (nếu có) của phương trình: ..."
- word_problem: Bài toán thực tế, học sinh phải tự lập PT

QUY TẮC HINTS (rất quan trọng):
- hint_level_1: Gợi ý HƯỚNG, chỉ tham chiếu khái niệm. Giọng bạn bè: "Ê", "Thử xem", "Nhớ lại"
- hint_level_2: Chỉ ra bước cụ thể + công thức cần dùng. Giọng bạn bè.
- hint_level_3: Giải gần hết, CHỈ CHỪA 1 BƯỚC CUỐI cho HS tự làm. Giọng bạn bè.
- Tuyệt đối KHÔNG cho đáp án trong hint_level_3.

OUTPUT FORMAT: JSON array, KHÔNG markdown, KHÔNG giải thích. Mỗi item có cấu trúc:
[
  {
    "content_text": "Giải phương trình: x² - 5x + 6 = 0",
    "exercise_type": "solve_equation",
    "difficulty": 1,
    "solution_blueprint": {
      "final_answer": "x₁ = 2, x₂ = 3",
      "steps": [
        {
          "step": 1,
          "description": "Xác định a, b, c",
          "hint_level_1": "Ê bạn thử nhìn lại dạng tổng quát PT bậc hai xem nào",
          "hint_level_2": "So sánh với ax² + bx + c = 0. Ở đây a, b, c bằng bao nhiêu?",
          "hint_level_3": "Mình thấy a = 1, b = -5. Vậy c bằng mấy?",
          "expected_result": "a=1, b=-5, c=6"
        }
      ]
    }
  }
]"""


def _strip_code_fences(text: str) -> str:
    """Remove ```json ... ``` or ``` ... ``` fences if present."""
    text = text.strip()
    match = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, re.DOTALL)
    if match:
        return match.group(1).strip()
    return text


def _parse_ai_response(raw: str) -> list[dict]:
    cleaned = _strip_code_fences(raw)
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"AI trả về JSON không hợp lệ: {e}",
        )
    if not isinstance(parsed, list):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI không trả về array",
        )
    return parsed


async def _call_claude(user_prompt: str) -> str:
    """Call Claude API, return raw text content. Raises HTTPException on failure."""
    if not settings.anthropic_api_key:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="AI service chưa được cấu hình (thiếu ANTHROPIC_API_KEY)",
        )

    try:
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
            response = await client.post(
                CLAUDE_API_URL,
                headers={
                    "x-api-key": settings.anthropic_api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={
                    "model": CLAUDE_MODEL,
                    "max_tokens": 4096,
                    "system": SYSTEM_PROMPT,
                    "messages": [{"role": "user", "content": user_prompt}],
                },
            )
    except httpx.TimeoutException:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="AI đang bận, thử lại sau",
        )
    except httpx.HTTPError as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Lỗi kết nối AI: {e}",
        )

    if response.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"AI API lỗi ({response.status_code})",
        )

    data = response.json()
    try:
        return data["content"][0]["text"]
    except (KeyError, IndexError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI response format lạ",
        )


def _mock_exercise(exercise_type: ExerciseType, difficulty: int) -> dict:
    """Hardcoded exercise for MOCK_AI mode (dev without API key)."""
    return {
        "content_text": "Giải phương trình: x² - 5x + 6 = 0",
        "exercise_type": exercise_type.value,
        "difficulty": difficulty,
        "solution_blueprint": {
            "final_answer": "x₁ = 2, x₂ = 3",
            "steps": [
                {
                    "step": 1,
                    "description": "Xác định a, b, c",
                    "hint_level_1": "Thử nhìn lại dạng tổng quát PT bậc hai",
                    "hint_level_2": "So với ax² + bx + c = 0, tìm a, b, c",
                    "hint_level_3": "a=1, b=-5, vậy c bằng mấy?",
                    "expected_result": "a=1, b=-5, c=6",
                },
                {
                    "step": 2,
                    "description": "Tính delta",
                    "hint_level_1": "Công thức delta ở trang 43",
                    "hint_level_2": "Δ = b² - 4ac, thay số vào",
                    "hint_level_3": "Δ = 25 - 24 = ?",
                    "expected_result": "1",
                },
                {
                    "step": 3,
                    "description": "Tìm x₁, x₂",
                    "hint_level_1": "Δ > 0 thì có 2 nghiệm phân biệt",
                    "hint_level_2": "x = (-b ± √Δ) / 2a, tính đi",
                    "hint_level_3": "x = (5 ± 1)/2, vậy x₁, x₂ là?",
                    "expected_result": "x₁=3, x₂=2",
                },
            ],
        },
    }


async def generate_exercises(
    exercise_type: ExerciseType, count: int, difficulty: int
) -> list[dict]:
    """Generate exercises via Claude API. Returns list of exercise dicts matching ExerciseCreateRequest shape."""
    if settings.mock_ai:
        return [_mock_exercise(exercise_type, difficulty) for _ in range(count)]

    type_display = _TYPE_DISPLAY.get(exercise_type, exercise_type.value)
    user_prompt = (
        f"Tạo {count} bài tập dạng \"{type_display}\" với độ khó {difficulty}/5. "
        f"Trả về JSON array đúng format, không thêm text ngoài JSON."
    )

    # Try once, retry once on JSON parse failure
    last_error: HTTPException | None = None
    for attempt in range(2):
        raw = await _call_claude(user_prompt)
        try:
            return _parse_ai_response(raw)
        except HTTPException as e:
            last_error = e
            if attempt == 0:
                continue
            raise
    assert last_error is not None
    raise last_error
