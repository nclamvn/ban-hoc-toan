// ManualExerciseModal — teacher creates exercise from scratch
'use client';

import { useState } from 'react';
import { api, ApiError } from '@/lib/api';

type ExerciseTypeValue = 'solve_equation' | 'find_roots' | 'word_problem';

interface Step {
  description: string;
  hint_level_1: string;
  hint_level_2: string;
  hint_level_3: string;
  expected_result: string;
}

const EMPTY_STEP: Step = {
  description: '',
  hint_level_1: '',
  hint_level_2: '',
  hint_level_3: '',
  expected_result: '',
};

interface Props {
  open: boolean;
  assignmentId: number;
  onClose: () => void;
  onCreated: () => void;
}

export default function ManualExerciseModal({
  open,
  assignmentId,
  onClose,
  onCreated,
}: Props) {
  const [contentText, setContentText] = useState('');
  const [exerciseType, setExerciseType] =
    useState<ExerciseTypeValue>('solve_equation');
  const [difficulty, setDifficulty] = useState(1);
  const [finalAnswer, setFinalAnswer] = useState('');
  const [steps, setSteps] = useState<Step[]>([{ ...EMPTY_STEP }]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!open) return null;

  function updateStep(i: number, key: keyof Step, value: string) {
    setSteps((prev) =>
      prev.map((s, idx) => (idx === i ? { ...s, [key]: value } : s))
    );
  }

  function addStep() {
    setSteps((prev) => [...prev, { ...EMPTY_STEP }]);
  }

  function removeStep(i: number) {
    setSteps((prev) => prev.filter((_, idx) => idx !== i));
  }

  function handleClose() {
    setContentText('');
    setFinalAnswer('');
    setSteps([{ ...EMPTY_STEP }]);
    setError(null);
    setDifficulty(1);
    onClose();
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (steps.length === 0) {
      setError('Phải có ít nhất 1 bước giải');
      return;
    }
    setLoading(true);
    try {
      await api.post(`/api/assignments/${assignmentId}/exercises/`, {
        content_text: contentText,
        exercise_type: exerciseType,
        difficulty,
        solution_blueprint: {
          final_answer: finalAnswer,
          steps: steps.map((s, idx) => ({ step: idx + 1, ...s })),
        },
      });
      onCreated();
      handleClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : 'Không tạo được');
      setLoading(false);
    }
  }

  return (
    <div
      className="fixed inset-0 bg-black/40 flex items-start justify-center z-50 p-4 overflow-y-auto"
      onClick={handleClose}
    >
      <div
        className="bg-white rounded-2xl p-6 w-full max-w-xl shadow-xl my-8"
        onClick={(e) => e.stopPropagation()}
      >
        <form onSubmit={handleSubmit} className="space-y-4">
          <h2 className="text-xl font-bold text-slate-900">Thêm câu hỏi</h2>

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Đề bài
            </label>
            <textarea
              value={contentText}
              onChange={(e) => setContentText(e.target.value)}
              rows={2}
              required
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:border-green-500 focus:outline-none resize-none"
              placeholder="VD: Giải phương trình x² - 5x + 6 = 0"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">
                Dạng
              </label>
              <select
                value={exerciseType}
                onChange={(e) =>
                  setExerciseType(e.target.value as ExerciseTypeValue)
                }
                className="w-full h-10 px-3 border border-gray-300 rounded-lg bg-white"
              >
                <option value="solve_equation">Giải PT</option>
                <option value="find_roots">Tìm nghiệm</option>
                <option value="word_problem">Bài toán thực tế</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">
                Độ khó
              </label>
              <select
                value={difficulty}
                onChange={(e) => setDifficulty(Number(e.target.value))}
                className="w-full h-10 px-3 border border-gray-300 rounded-lg bg-white"
              >
                {[1, 2, 3, 4, 5].map((n) => (
                  <option key={n} value={n}>
                    {n}/5
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Đáp án cuối
            </label>
            <input
              type="text"
              value={finalAnswer}
              onChange={(e) => setFinalAnswer(e.target.value)}
              required
              className="w-full h-10 px-3 border border-gray-300 rounded-lg"
              placeholder="VD: x₁ = 2, x₂ = 3"
            />
          </div>

          <div>
            <p className="text-sm font-medium text-slate-700 mb-2">Các bước giải</p>
            <p className="text-xs text-slate-500 mb-2">
              Hints có thể để trống → hệ thống tự điền mặc định
            </p>
            <div className="space-y-3">
              {steps.map((s, i) => (
                <div
                  key={i}
                  className="border border-gray-200 rounded-lg p-3 space-y-2"
                >
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-semibold text-slate-700">
                      Bước {i + 1}
                    </span>
                    {steps.length > 1 && (
                      <button
                        type="button"
                        onClick={() => removeStep(i)}
                        className="text-xs text-red-500 hover:text-red-700"
                      >
                        Xoá bước
                      </button>
                    )}
                  </div>
                  <input
                    type="text"
                    value={s.description}
                    onChange={(e) => updateStep(i, 'description', e.target.value)}
                    required
                    placeholder="Mô tả bước"
                    className="w-full h-9 px-2 border border-gray-300 rounded text-sm"
                  />
                  <input
                    type="text"
                    value={s.expected_result}
                    onChange={(e) =>
                      updateStep(i, 'expected_result', e.target.value)
                    }
                    required
                    placeholder="Kết quả mong đợi"
                    className="w-full h-9 px-2 border border-gray-300 rounded text-sm"
                  />
                  <input
                    type="text"
                    value={s.hint_level_1}
                    onChange={(e) => updateStep(i, 'hint_level_1', e.target.value)}
                    placeholder="Hint 1 (optional)"
                    className="w-full h-9 px-2 border border-gray-200 rounded text-xs text-slate-600"
                  />
                  <input
                    type="text"
                    value={s.hint_level_2}
                    onChange={(e) => updateStep(i, 'hint_level_2', e.target.value)}
                    placeholder="Hint 2 (optional)"
                    className="w-full h-9 px-2 border border-gray-200 rounded text-xs text-slate-600"
                  />
                  <input
                    type="text"
                    value={s.hint_level_3}
                    onChange={(e) => updateStep(i, 'hint_level_3', e.target.value)}
                    placeholder="Hint 3 (optional)"
                    className="w-full h-9 px-2 border border-gray-200 rounded text-xs text-slate-600"
                  />
                </div>
              ))}
            </div>
            <button
              type="button"
              onClick={addStep}
              className="mt-2 text-sm text-green-600 hover:text-green-700 font-medium"
            >
              + Thêm bước
            </button>
          </div>

          {error && <p className="text-red-500 text-sm">{error}</p>}

          <div className="flex gap-3 pt-2">
            <button
              type="button"
              onClick={handleClose}
              className="flex-1 h-11 border border-gray-300 rounded-lg text-slate-700 font-medium hover:bg-gray-50"
            >
              Huỷ
            </button>
            <button
              type="submit"
              disabled={loading}
              className="flex-1 h-11 bg-green-600 hover:bg-green-700 disabled:bg-green-300 text-white font-semibold rounded-lg"
            >
              {loading ? 'Đang lưu...' : 'Lưu câu hỏi'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
