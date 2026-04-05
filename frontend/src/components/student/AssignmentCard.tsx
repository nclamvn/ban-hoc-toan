// AssignmentCard (student view) — progress bar + deadline + "Làm" button
'use client';

import Link from 'next/link';
import { formatDeadline } from '@/lib/format';

interface Props {
  id: number;
  title: string;
  deadline: string | null;
  exerciseCount: number;
  completedCount: number;
  isOverdue: boolean;
}

export default function StudentAssignmentCard({
  id,
  title,
  deadline,
  exerciseCount,
  completedCount,
  isOverdue,
}: Props) {
  const percent =
    exerciseCount > 0 ? Math.round((completedCount / exerciseCount) * 100) : 0;

  return (
    <div
      className={`bg-white rounded-xl border-2 p-4 ${
        isOverdue ? 'border-red-400' : 'border-gray-200'
      }`}
    >
      <div className="flex items-start justify-between gap-3 mb-2">
        <h3 className="font-semibold text-slate-900 truncate flex-1">{title}</h3>
        {isOverdue && (
          <span className="text-xs font-medium text-red-500 whitespace-nowrap">
            Quá hạn
          </span>
        )}
      </div>
      <p className="text-sm text-slate-500 mb-2">
        {exerciseCount} câu
        <span className="mx-2">|</span>
        Đã làm: {completedCount}/{exerciseCount}
      </p>
      <div className="flex items-center gap-3 mb-3">
        <span className="text-xs text-slate-500 whitespace-nowrap">
          Hạn: {formatDeadline(deadline)}
        </span>
        <div className="flex-1 h-2 bg-gray-200 rounded-full overflow-hidden">
          <div
            className="h-full bg-blue-500 transition-all"
            style={{ width: `${percent}%` }}
          />
        </div>
        <span className="text-xs text-slate-500 w-10 text-right">{percent}%</span>
      </div>
      <Link
        href={`/student/assignment/${id}`}
        className="block w-full text-center h-11 leading-[2.75rem] bg-blue-600 hover:bg-blue-700 text-white font-semibold rounded-lg transition-colors"
      >
        Làm →
      </Link>
    </div>
  );
}
