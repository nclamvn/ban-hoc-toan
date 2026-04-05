// AIGeneratePanel — configure + call AI generation, preview with checkboxes, save selected
'use client';

import { useState } from 'react';
import { api, ApiError } from '@/lib/api';
import type { ExerciseData } from './ExerciseCard';

type ExerciseTypeValue = 'solve_equation' | 'find_roots' | 'word_problem';

interface GeneratedExercise {
  content_text: string;
  exercise_type: ExerciseTypeValue;
  difficulty: number;
  solution_blueprint: ExerciseData['solution_blueprint'];
}

interface Props {
  assignmentId: number;
  onSaved: () => void;
}

const TYPE_LABELS: Record<ExerciseTypeValue, string> = {
  solve_equation: 'Giải phương trình',
  find_roots: 'Tìm nghiệm',
  word_problem: 'Bài toán thực tế',
};

export default function AIGeneratePanel({ assignmentId, onSaved }: Props) {
  const [exerciseType, setExerciseType] =
    useState<ExerciseTypeValue>('solve_equation');
  const [count, setCount] = useState(3);
  const [difficulty, setDifficulty] = useState(2);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [proposed, setProposed] = useState<GeneratedExercise[]>([]);
  const [selected, setSelected] = useState<Set<number>>(new Set());

  async function handleGenerate() {
    setError(null);
    setLoading(true);
    setProposed([]);
    setSelected(new Set());
    try {
      const res = await api.post<{ exercises: GeneratedExercise[] }>(
        `/api/assignments/${assignmentId}/exercises/ai-generate`,
        { exercise_type: exerciseType, count, difficulty }
      );
      setProposed(res.exercises);
      setSelected(new Set(res.exercises.map((_, i) => i)));
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : 'AI không phản hồi');
    } finally {
      setLoading(false);
    }
  }

  function toggle(i: number) {
    const next = new Set(selected);
    if (next.has(i)) next.delete(i);
    else next.add(i);
    setSelected(next);
  }

  async function handleSaveSelected() {
    const picks = proposed.filter((_, i) => selected.has(i));
    if (picks.length === 0) return;
    setSaving(true);
    setError(null);
    try {
      for (const ex of picks) {
        await api.post(`/api/assignments/${assignmentId}/exercises/`, ex);
      }
      setProposed([]);
      setSelected(new Set());
      onSaved();
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : 'Không lưu được');
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="bg-white rounded-xl border border-purple-200 p-4 space-y-3">
      <h3 className="font-semibold text-slate-900">🤖 Tạo bài bằng AI</h3>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">
            Dạng bài
          </label>
          <select
            value={exerciseType}
            onChange={(e) =>
              setExerciseType(e.target.value as ExerciseTypeValue)
            }
            className="w-full h-10 px-3 border border-gray-300 rounded-lg text-sm bg-white"
          >
            {Object.entries(TYPE_LABELS).map(([v, label]) => (
              <option key={v} value={v}>
                {label}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">
            Số lượng
          </label>
          <input
            type="number"
            min={1}
            max={10}
            value={count}
            onChange={(e) =>
              setCount(Math.max(1, Math.min(10, Number(e.target.value) || 1)))
            }
            className="w-full h-10 px-3 border border-gray-300 rounded-lg text-sm"
          />
        </div>
        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">
            Độ khó
          </label>
          <select
            value={difficulty}
            onChange={(e) => setDifficulty(Number(e.target.value))}
            className="w-full h-10 px-3 border border-gray-300 rounded-lg text-sm bg-white"
          >
            {[1, 2, 3, 4, 5].map((n) => (
              <option key={n} value={n}>
                {'⭐'.repeat(n)} {n}/5
              </option>
            ))}
          </select>
        </div>
      </div>

      <button
        type="button"
        onClick={handleGenerate}
        disabled={loading}
        className="w-full h-11 bg-purple-600 hover:bg-purple-700 disabled:bg-purple-300 text-white font-semibold rounded-lg transition-colors"
      >
        {loading ? 'AI đang soạn bài...' : 'Tạo bài ✨'}
      </button>

      {error && <p className="text-red-500 text-sm">{error}</p>}

      {proposed.length > 0 && (
        <div className="space-y-2 pt-2 border-t border-gray-100">
          <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide">
            ─── Bài AI đề xuất ({proposed.length}) ───
          </p>
          {proposed.map((ex, i) => (
            <label
              key={i}
              className="flex items-start gap-2 p-2 rounded-lg hover:bg-gray-50 cursor-pointer"
            >
              <input
                type="checkbox"
                checked={selected.has(i)}
                onChange={() => toggle(i)}
                className="mt-1"
              />
              <span className="text-sm text-slate-700 flex-1">
                {i + 1}. {ex.content_text}
              </span>
            </label>
          ))}
          <button
            type="button"
            onClick={handleSaveSelected}
            disabled={saving || selected.size === 0}
            className="w-full h-11 bg-green-600 hover:bg-green-700 disabled:bg-green-300 text-white font-semibold rounded-lg"
          >
            {saving
              ? 'Đang lưu...'
              : `Lưu ${selected.size} bài đã chọn`}
          </button>
        </div>
      )}
    </div>
  );
}
