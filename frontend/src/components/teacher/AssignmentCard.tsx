// AssignmentCard (teacher view) — shows title, class, count, deadline
'use client';

import Link from 'next/link';
import { formatDeadline, isOverdue } from '@/lib/format';

interface Props {
  id: number;
  title: string;
  className: string;
  exerciseCount: number;
  deadline: string | null;
}

export default function AssignmentCard({
  id,
  title,
  className,
  exerciseCount,
  deadline,
}: Props) {
  const overdue = isOverdue(deadline);
  return (
    <Link
      href={`/teacher/assignment/${id}`}
      className="block bg-white rounded-xl border border-gray-200 p-4 hover:border-green-400 transition-colors"
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex-1 min-w-0">
          <h3 className="font-semibold text-slate-900 truncate">
            {title} <span className="text-slate-400 font-normal">— {className}</span>
          </h3>
          <p className="text-sm text-slate-500 mt-1">
            {exerciseCount} câu
            <span className="mx-2">|</span>
            Hạn:{' '}
            <span className={overdue ? 'text-red-500 font-medium' : ''}>
              {formatDeadline(deadline)}
            </span>
          </p>
        </div>
        <span className="text-slate-400">→</span>
      </div>
    </Link>
  );
}
