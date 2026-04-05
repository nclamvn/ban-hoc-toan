// EscalationCard — shows student stuck info + action buttons
'use client';

import Link from 'next/link';
import { timeAgo, timeAgoColor } from '@/lib/timeago';

export interface Escalation {
  id: number;
  student_name: string;
  class_name: string;
  exercise_content_text: string;
  exercise_difficulty: number;
  stuck_at_step: number;
  total_steps: number;
  teacher_resolved: boolean;
  created_at: string;
  resolved_at: string | null;
  session_id: number;
}

interface Props {
  escalation: Escalation;
  onResolve: (id: number) => void;
  onReopen: (id: number) => void;
  busy?: boolean;
}

export default function EscalationCard({
  escalation: e,
  onResolve,
  onReopen,
  busy = false,
}: Props) {
  const isResolved = e.teacher_resolved;

  async function handleReopen() {
    if (
      !confirm(
        `Mở lại bài cho ${e.student_name}? HS sẽ được thử lại bước kẹt với 3 gợi ý mới.`
      )
    )
      return;
    onReopen(e.id);
  }

  return (
    <div
      className={`rounded-xl border-l-4 p-4 ${
        isResolved
          ? 'border-green-500 bg-gray-50 opacity-75'
          : 'border-red-500 bg-white'
      }`}
    >
      <div className="flex items-start justify-between gap-2 mb-1">
        <div className="flex-1 min-w-0">
          <p className="font-semibold text-slate-900">
            {isResolved ? '✅' : '🔴'} {e.student_name}
            <span className="text-slate-400 font-normal"> — {e.class_name}</span>
          </p>
        </div>
      </div>
      <p className="text-sm text-slate-700 mb-1 break-words">
        Bài: {e.exercise_content_text}
      </p>
      <p className="text-xs text-slate-500 mb-3">
        Kẹt bước {e.stuck_at_step}/{e.total_steps}
        <span className="mx-1">|</span>
        Độ khó {e.exercise_difficulty}
        <span className="mx-1">|</span>
        <span
          className={
            isResolved
              ? 'text-gray-500'
              : timeAgoColor(e.created_at)
          }
        >
          {isResolved && e.resolved_at
            ? `Đã xử lý ${timeAgo(e.resolved_at)}`
            : timeAgo(e.created_at)}
        </span>
      </p>

      {!isResolved && (
        <div className="flex flex-wrap gap-2">
          <Link
            href={`/teacher/chat-view/${e.session_id}`}
            className="h-9 px-3 leading-9 text-sm bg-blue-600 hover:bg-blue-700 text-white font-medium rounded-lg"
          >
            Xem chat
          </Link>
          <button
            type="button"
            onClick={handleReopen}
            disabled={busy}
            className="h-9 px-3 text-sm bg-yellow-500 hover:bg-yellow-600 disabled:bg-yellow-300 text-white font-medium rounded-lg"
          >
            Mở lại 🔄
          </button>
          <button
            type="button"
            onClick={() => onResolve(e.id)}
            disabled={busy}
            className="h-9 px-3 text-sm bg-green-600 hover:bg-green-700 disabled:bg-green-300 text-white font-medium rounded-lg"
          >
            Đã hỗ trợ ✓
          </button>
        </div>
      )}
    </div>
  );
}
