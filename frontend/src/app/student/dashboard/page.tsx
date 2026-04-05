// Student dashboard — real content: list of assignments with progress
'use client';

import { useRouter } from 'next/navigation';
import { useCallback, useEffect, useState } from 'react';
import StudentAssignmentCard from '@/components/student/AssignmentCard';
import { api, ApiError } from '@/lib/api';
import { clearAuth, getRole, getUser, isAuthenticated } from '@/lib/auth';

interface StudentUser {
  id: number;
  display_name: string;
  class_id: number;
  class_name: string;
}

interface AssignmentItem {
  id: number;
  title: string;
  description: string | null;
  deadline: string | null;
  exercise_count: number;
  completed_count: number;
  is_overdue: boolean;
}

export default function StudentDashboard() {
  const router = useRouter();
  const [user, setUser] = useState<StudentUser | null>(null);
  const [assignments, setAssignments] = useState<AssignmentItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadAssignments = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get<{ assignments: AssignmentItem[] }>(
        '/api/student/assignments'
      );
      setAssignments(res.assignments);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        clearAuth();
        router.replace('/student/join');
        return;
      }
      setError('Không thể tải bài tập');
    } finally {
      setLoading(false);
    }
  }, [router]);

  useEffect(() => {
    if (!isAuthenticated() || getRole() !== 'student') {
      router.replace('/student/join');
      return;
    }
    setUser(getUser<StudentUser>());
    loadAssignments();
  }, [router, loadAssignments]);

  function handleLogout() {
    clearAuth();
    router.replace('/student/join');
  }

  if (!user) {
    return (
      <main className="min-h-screen flex items-center justify-center">
        <p className="text-slate-500">Đang tải...</p>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-sky-50 px-4 py-6">
      <div className="max-w-2xl mx-auto">
        <div className="flex items-start justify-between mb-6">
          <div>
            <h1 className="text-xl font-bold text-slate-900">
              Bạn Học Toán 📚
            </h1>
            <p className="text-sm text-slate-600 mt-0.5">
              {user.display_name} — {user.class_name}
            </p>
          </div>
          <button
            onClick={handleLogout}
            className="text-sm text-slate-500 hover:text-slate-700 underline"
          >
            Đăng xuất
          </button>
        </div>

        <h2 className="text-sm font-semibold text-slate-600 uppercase tracking-wide mb-3">
          📝 Bài tập của bạn
        </h2>

        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 p-3 rounded-lg mb-4 text-sm">
            {error}
          </div>
        )}

        {loading && assignments.length === 0 ? (
          <p className="text-sm text-slate-500">Đang tải...</p>
        ) : assignments.length === 0 ? (
          <p className="text-sm text-slate-500 bg-white rounded-xl p-4 border border-gray-200">
            Chưa có bài tập nào. Chờ thầy cô giao bài nhé!
          </p>
        ) : (
          <div className="space-y-3">
            {assignments.map((a) => (
              <StudentAssignmentCard
                key={a.id}
                id={a.id}
                title={a.title}
                deadline={a.deadline}
                exerciseCount={a.exercise_count}
                completedCount={a.completed_count}
                isOverdue={a.is_overdue}
              />
            ))}
          </div>
        )}
      </div>
    </main>
  );
}
