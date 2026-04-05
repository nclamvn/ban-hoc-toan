// Student assignment detail — list exercises with status, navigate to chat
'use client';

import Link from 'next/link';
import { useParams, useRouter } from 'next/navigation';
import { useCallback, useEffect, useState } from 'react';
import { api, ApiError } from '@/lib/api';
import { clearAuth, getRole, isAuthenticated } from '@/lib/auth';

type Status = 'not_started' | 'in_progress' | 'completed' | 'escalated';

interface StudentExercise {
  id: number;
  content_text: string;
  exercise_type: string;
  difficulty: number;
  status: Status;
}

const STATUS_CONFIG: Record<
  Status,
  { icon: string; label: string; cta: string | null; color: string }
> = {
  completed: {
    icon: '✅',
    label: 'Đã hoàn thành',
    cta: null,
    color: 'text-green-700',
  },
  in_progress: {
    icon: '🔄',
    label: 'Đang làm',
    cta: 'Tiếp tục làm →',
    color: 'text-blue-700',
  },
  not_started: {
    icon: '⬜',
    label: 'Chưa bắt đầu',
    cta: 'Bắt đầu →',
    color: 'text-slate-500',
  },
  escalated: {
    icon: '⚠️',
    label: 'Cần giúp từ giáo viên',
    cta: 'Xem lại',
    color: 'text-red-600',
  },
};

export default function StudentAssignmentDetail() {
  const router = useRouter();
  const params = useParams();
  const assignmentId = Number(params?.id);

  const [title, setTitle] = useState('');
  const [exercises, setExercises] = useState<StudentExercise[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get<{
        exercises: StudentExercise[];
        assignment_title: string;
      }>(`/api/student/assignments/${assignmentId}/exercises`);
      setExercises(res.exercises);
      setTitle(res.assignment_title);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        clearAuth();
        router.replace('/student/join');
        return;
      }
      setError(
        err instanceof ApiError ? err.detail : 'Không tải được bài tập'
      );
    } finally {
      setLoading(false);
    }
  }, [assignmentId, router]);

  useEffect(() => {
    if (!isAuthenticated() || getRole() !== 'student') {
      router.replace('/student/join');
      return;
    }
    if (assignmentId) load();
  }, [router, assignmentId, load]);

  return (
    <main className="min-h-screen bg-sky-50 px-4 py-6">
      <div className="max-w-2xl mx-auto">
        <div className="flex items-center gap-3 mb-6">
          <Link
            href="/student/dashboard"
            className="text-slate-500 hover:text-slate-800"
          >
            ←
          </Link>
          <h1 className="text-xl font-bold text-slate-900 flex-1 truncate">
            {title || '...'}
          </h1>
        </div>

        <h2 className="text-sm font-semibold text-slate-600 uppercase tracking-wide mb-3">
          📝 Câu hỏi
        </h2>

        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 p-3 rounded-lg mb-4 text-sm">
            {error}
          </div>
        )}

        {loading && exercises.length === 0 ? (
          <p className="text-sm text-slate-500">Đang tải...</p>
        ) : exercises.length === 0 ? (
          <p className="text-sm text-slate-500 bg-white rounded-xl p-4 border border-gray-200">
            Chưa có câu hỏi nào
          </p>
        ) : (
          <div className="space-y-3">
            {exercises.map((ex, i) => {
              const cfg = STATUS_CONFIG[ex.status];
              return (
                <div
                  key={ex.id}
                  className="bg-white rounded-xl border border-gray-200 p-4"
                >
                  <p className="font-medium text-slate-900 mb-2">
                    {i + 1}. {ex.content_text}
                  </p>
                  <div className="flex items-center justify-between gap-3">
                    <span className={`text-sm ${cfg.color}`}>
                      {cfg.icon} {cfg.label}
                    </span>
                    {cfg.cta && (
                      <Link
                        href={`/student/chat/${ex.id}`}
                        className="h-10 px-4 leading-10 bg-blue-600 hover:bg-blue-700 text-white text-sm font-semibold rounded-lg whitespace-nowrap"
                      >
                        {cfg.cta}
                      </Link>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </main>
  );
}
