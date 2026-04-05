// Teacher assignment detail — list exercises + AI generate + manual add
'use client';

import Link from 'next/link';
import { useParams, useRouter } from 'next/navigation';
import { useCallback, useEffect, useState } from 'react';
import AIGeneratePanel from '@/components/teacher/AIGeneratePanel';
import ExerciseCard, {
  ExerciseData,
} from '@/components/teacher/ExerciseCard';
import ManualExerciseModal from '@/components/teacher/ManualExerciseModal';
import { api, ApiError } from '@/lib/api';
import { clearAuth, getRole, isAuthenticated } from '@/lib/auth';

export default function TeacherAssignmentDetail() {
  const router = useRouter();
  const params = useParams();
  const assignmentId = Number(params?.id);

  const [title, setTitle] = useState('');
  const [exercises, setExercises] = useState<ExerciseData[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showManual, setShowManual] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get<{
        exercises: ExerciseData[];
        assignment_title: string;
      }>(`/api/assignments/${assignmentId}/exercises/`);
      setExercises(res.exercises);
      setTitle(res.assignment_title);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        clearAuth();
        router.replace('/teacher/login');
        return;
      }
      setError(
        err instanceof ApiError ? err.detail : 'Không tải được bài giao'
      );
    } finally {
      setLoading(false);
    }
  }, [assignmentId, router]);

  useEffect(() => {
    if (!isAuthenticated() || getRole() !== 'teacher') {
      router.replace('/teacher/login');
      return;
    }
    if (assignmentId) load();
  }, [router, assignmentId, load]);

  async function handleDelete(id: number) {
    try {
      await api.del(`/api/assignments/${assignmentId}/exercises/${id}`);
    } catch {
      // ignore — reload will show current state
    }
    load();
  }

  return (
    <main className="min-h-screen bg-green-50 px-4 py-6">
      <div className="max-w-3xl mx-auto">
        <div className="flex items-center gap-3 mb-6">
          <Link
            href="/teacher/dashboard"
            className="text-slate-500 hover:text-slate-800"
          >
            ←
          </Link>
          <h1 className="text-xl font-bold text-slate-900 flex-1 truncate">
            {title || '...'}
          </h1>
        </div>

        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 p-3 rounded-lg mb-4 text-sm">
            {error}
          </div>
        )}

        <section className="mb-6">
          <h2 className="text-sm font-semibold text-slate-600 uppercase tracking-wide mb-3">
            📝 Câu hỏi ({exercises.length})
          </h2>
          {loading && exercises.length === 0 ? (
            <p className="text-sm text-slate-500">Đang tải...</p>
          ) : exercises.length === 0 ? (
            <p className="text-sm text-slate-500 bg-white rounded-xl p-4 border border-gray-200">
              Chưa có câu hỏi nào. Dùng AI hoặc thêm thủ công bên dưới.
            </p>
          ) : (
            <div className="space-y-2">
              {exercises.map((ex, i) => (
                <ExerciseCard
                  key={ex.id}
                  index={i + 1}
                  exercise={ex}
                  onDelete={handleDelete}
                />
              ))}
            </div>
          )}
        </section>

        <section className="mb-6">
          <AIGeneratePanel assignmentId={assignmentId} onSaved={load} />
        </section>

        <button
          onClick={() => setShowManual(true)}
          className="w-full h-12 border-2 border-dashed border-green-400 text-green-700 font-medium rounded-xl hover:bg-green-100 transition-colors"
        >
          + Thêm bài thủ công
        </button>
      </div>

      <ManualExerciseModal
        open={showManual}
        assignmentId={assignmentId}
        onClose={() => setShowManual(false)}
        onCreated={load}
      />
    </main>
  );
}
