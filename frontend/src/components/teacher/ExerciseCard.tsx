// ExerciseCard — expandable card showing exercise + solution blueprint
'use client';

import { useState } from 'react';

export interface SolutionStep {
  step: number;
  description: string;
  hint_level_1: string;
  hint_level_2: string;
  hint_level_3: string;
  expected_result: string;
}

export interface SolutionBlueprint {
  final_answer: string;
  steps: SolutionStep[];
}

export interface ExerciseData {
  id: number;
  content_text: string;
  exercise_type: string;
  difficulty: number;
  solution_blueprint: SolutionBlueprint;
}

interface Props {
  index: number;
  exercise: ExerciseData;
  onDelete: (id: number) => void;
}

function stars(n: number): string {
  return '⭐'.repeat(Math.max(1, Math.min(5, n)));
}

export default function ExerciseCard({ index, exercise, onDelete }: Props) {
  const [expanded, setExpanded] = useState(false);

  async function handleDelete(e: React.MouseEvent) {
    e.stopPropagation();
    if (!confirm('Xoá câu hỏi này?')) return;
    onDelete(exercise.id);
  }

  return (
    <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
      <button
        type="button"
        onClick={() => setExpanded((v) => !v)}
        className="w-full text-left p-4 hover:bg-gray-50 transition-colors"
      >
        <div className="flex items-start justify-between gap-3">
          <div className="flex-1 min-w-0">
            <p className="font-medium text-slate-900">
              {index}. {exercise.content_text}
            </p>
            <p className="text-xs text-slate-500 mt-1">
              {stars(exercise.difficulty)} Độ khó: {exercise.difficulty}
            </p>
          </div>
          <div className="flex items-center gap-2">
            <span
              role="button"
              onClick={handleDelete}
              className="text-slate-400 hover:text-red-500 cursor-pointer text-sm px-1"
              aria-label="Xoá"
            >
              🗑️
            </span>
            <span className="text-slate-400 text-xs">
              {expanded ? '▲' : '▼'}
            </span>
          </div>
        </div>
      </button>

      {expanded && (
        <div className="px-4 pb-4 border-t border-gray-100 pt-3 space-y-3">
          <div>
            <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2">
              📋 Lời giải ({exercise.solution_blueprint.steps.length} bước)
            </p>
            <ol className="space-y-3">
              {exercise.solution_blueprint.steps.map((s) => (
                <li
                  key={s.step}
                  className="text-sm border-l-2 border-green-200 pl-3"
                >
                  <p className="font-medium text-slate-800">
                    Bước {s.step}: {s.description}
                  </p>
                  <div className="mt-1 space-y-0.5 text-xs text-slate-600">
                    <p>
                      <span className="text-slate-400">Hint 1:</span>{' '}
                      {s.hint_level_1}
                    </p>
                    <p>
                      <span className="text-slate-400">Hint 2:</span>{' '}
                      {s.hint_level_2}
                    </p>
                    <p>
                      <span className="text-slate-400">Hint 3:</span>{' '}
                      {s.hint_level_3}
                    </p>
                    <p className="text-slate-500">
                      <span className="text-slate-400">Kết quả:</span>{' '}
                      {s.expected_result}
                    </p>
                  </div>
                </li>
              ))}
            </ol>
          </div>
          <p className="text-sm font-medium text-green-700 bg-green-50 rounded-lg p-2">
            Đáp án: {exercise.solution_blueprint.final_answer}
          </p>
        </div>
      )}
    </div>
  );
}
