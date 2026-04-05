// Teacher dashboard — overview stats, escalations, classes, assignments
'use client';

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useCallback, useEffect, useState } from 'react';
import AssignmentCard from '@/components/teacher/AssignmentCard';
import ClassCard from '@/components/teacher/ClassCard';
import CreateAssignmentModal from '@/components/teacher/CreateAssignmentModal';
import CreateClassModal from '@/components/teacher/CreateClassModal';
import EscalationCard, {
  Escalation,
} from '@/components/teacher/EscalationCard';
import { api, ApiError } from '@/lib/api';
import { clearAuth, getRole, getUser, isAuthenticated } from '@/lib/auth';

interface TeacherUser {
  id: number;
  name: string;
  email: string;
}

interface ClassItem {
  id: number;
  name: string;
  class_code: string;
  student_count: number;
  created_at: string;
}

interface AssignmentItem {
  id: number;
  title: string;
  class_id: number;
  class_name: string;
  deadline: string | null;
  exercise_count: number;
  created_at: string;
}

interface OverviewResponse {
  total_classes: number;
  total_students: number;
  total_assignments: number;
  active_escalations: number;
  recent_escalations: Escalation[];
}

export default function TeacherDashboard() {
  const router = useRouter();
  const [user, setUser] = useState<TeacherUser | null>(null);
  const [classes, setClasses] = useState<ClassItem[]>([]);
  const [assignments, setAssignments] = useState<AssignmentItem[]>([]);
  const [overview, setOverview] = useState<OverviewResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showClassModal, setShowClassModal] = useState(false);
  const [showAssignmentModal, setShowAssignmentModal] = useState(false);
  const [busyEscId, setBusyEscId] = useState<number | null>(null);

  const loadData = useCallback(
    async (silent = false) => {
      if (!silent) setLoading(true);
      setError(null);
      try {
        const [cRes, aRes, oRes] = await Promise.all([
          api.get<{ classes: ClassItem[] }>('/api/classes/'),
          api.get<{ assignments: AssignmentItem[] }>('/api/assignments/'),
          api.get<OverviewResponse>('/api/teacher/overview'),
        ]);
        setClasses(cRes.classes);
        setAssignments(aRes.assignments);
        setOverview(oRes);
      } catch (err) {
        if (err instanceof ApiError && err.status === 401) {
          clearAuth();
          router.replace('/teacher/login');
          return;
        }
        if (!silent) setError('Không thể tải dữ liệu');
      } finally {
        if (!silent) setLoading(false);
      }
    },
    [router]
  );

  // Refresh overview only (polling)
  const refreshOverview = useCallback(async () => {
    try {
      const oRes = await api.get<OverviewResponse>('/api/teacher/overview');
      setOverview(oRes);
    } catch {
      // silent fail on polling
    }
  }, []);

  useEffect(() => {
    if (!isAuthenticated() || getRole() !== 'teacher') {
      router.replace('/teacher/login');
      return;
    }
    setUser(getUser<TeacherUser>());
    loadData();
  }, [router, loadData]);

  // Polling 30s for escalations
  useEffect(() => {
    const interval = setInterval(refreshOverview, 30_000);
    return () => clearInterval(interval);
  }, [refreshOverview]);

  async function handleResolveEscalation(
    id: number,
    action: 'resolve' | 'reopen'
  ) {
    setBusyEscId(id);
    try {
      await api.patch(`/api/teacher/escalations/${id}/resolve`, { action });
      await refreshOverview();
    } catch (err) {
      setError(
        err instanceof ApiError ? err.detail : 'Không thực hiện được'
      );
    } finally {
      setBusyEscId(null);
    }
  }

  function handleLogout() {
    clearAuth();
    router.replace('/teacher/login');
  }

  if (!user) {
    return (
      <main className="min-h-screen flex items-center justify-center">
        <p className="text-slate-500">Đang tải...</p>
      </main>
    );
  }

  const escalations = overview?.recent_escalations ?? [];
  const unresolvedCount = overview?.active_escalations ?? 0;

  return (
    <main className="min-h-screen bg-green-50 px-4 py-6">
      <div className="max-w-4xl mx-auto">
        <div className="flex items-start justify-between mb-6">
          <div>
            <h1 className="text-xl font-bold text-slate-900">
              Bạn Học Toán 📚
            </h1>
            <p className="text-sm text-slate-600 mt-0.5">Chào {user.name}</p>
          </div>
          <button
            onClick={handleLogout}
            className="text-sm text-slate-500 hover:text-slate-700 underline"
          >
            Đăng xuất
          </button>
        </div>

        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 p-3 rounded-lg mb-4 text-sm">
            {error}
          </div>
        )}

        {/* Overview stats */}
        <section className="mb-8">
          <h2 className="text-sm font-semibold text-slate-600 uppercase tracking-wide mb-3">
            📊 Tổng quan
          </h2>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div className="bg-white rounded-xl p-4 border border-gray-200">
              <p className="text-2xl font-bold text-slate-900">
                {overview?.total_classes ?? classes.length}
              </p>
              <p className="text-sm text-slate-500">Lớp</p>
            </div>
            <div className="bg-white rounded-xl p-4 border border-gray-200">
              <p className="text-2xl font-bold text-slate-900">
                {overview?.total_students ?? 0}
              </p>
              <p className="text-sm text-slate-500">Học sinh</p>
            </div>
            <div className="bg-white rounded-xl p-4 border border-gray-200">
              <p className="text-2xl font-bold text-slate-900">
                {overview?.total_assignments ?? assignments.length}
              </p>
              <p className="text-sm text-slate-500">Bài giao</p>
            </div>
            <Link
              href="/teacher/escalations"
              className={`rounded-xl p-4 border transition-colors ${
                unresolvedCount > 0
                  ? 'bg-red-50 border-red-200 hover:bg-red-100 animate-pulse-subtle'
                  : 'bg-green-50 border-green-200 hover:bg-green-100'
              }`}
            >
              <p
                className={`text-2xl font-bold ${
                  unresolvedCount > 0 ? 'text-red-700' : 'text-green-700'
                }`}
              >
                {unresolvedCount > 0 ? `⚠️ ${unresolvedCount}` : '🎉 0'}
              </p>
              <p className="text-xs text-slate-600">
                {unresolvedCount > 0 ? 'HS cần hỗ trợ' : 'Không có HS kẹt'}
              </p>
            </Link>
          </div>
        </section>

        {/* Escalations */}
        {escalations.length > 0 && (
          <section className="mb-8">
            <div className="flex items-center justify-between mb-3">
              <h2 className="text-sm font-semibold text-slate-600 uppercase tracking-wide">
                ⚠️ Học sinh cần hỗ trợ ({unresolvedCount})
              </h2>
              <Link
                href="/teacher/escalations"
                className="text-xs text-green-700 hover:text-green-900 font-medium"
              >
                Xem tất cả →
              </Link>
            </div>
            <div className="space-y-2">
              {escalations.slice(0, 3).map((e) => (
                <EscalationCard
                  key={e.id}
                  escalation={e}
                  onResolve={(id) => handleResolveEscalation(id, 'resolve')}
                  onReopen={(id) => handleResolveEscalation(id, 'reopen')}
                  busy={busyEscId === e.id}
                />
              ))}
            </div>
          </section>
        )}

        {/* Classes */}
        <section className="mb-8">
          <h2 className="text-sm font-semibold text-slate-600 uppercase tracking-wide mb-3">
            📚 Lớp học của bạn
          </h2>
          {loading && classes.length === 0 ? (
            <p className="text-sm text-slate-500">Đang tải...</p>
          ) : classes.length === 0 ? (
            <p className="text-sm text-slate-500 bg-white rounded-xl p-4 border border-gray-200">
              Chưa có lớp nào. Tạo lớp đầu tiên nhé!
            </p>
          ) : (
            <div className="space-y-2">
              {classes.map((c) => (
                <ClassCard
                  key={c.id}
                  id={c.id}
                  name={c.name}
                  classCode={c.class_code}
                  studentCount={c.student_count}
                />
              ))}
            </div>
          )}
          <button
            onClick={() => setShowClassModal(true)}
            className="mt-3 w-full h-12 border-2 border-dashed border-green-400 text-green-700 font-medium rounded-xl hover:bg-green-100 transition-colors"
          >
            + Tạo lớp mới
          </button>
        </section>

        {/* Assignments */}
        <section className="mb-8">
          <h2 className="text-sm font-semibold text-slate-600 uppercase tracking-wide mb-3">
            📝 Bài giao gần đây
          </h2>
          {assignments.length === 0 ? (
            <p className="text-sm text-slate-500 bg-white rounded-xl p-4 border border-gray-200">
              Chưa có bài giao nào.
            </p>
          ) : (
            <div className="space-y-2">
              {assignments.slice(0, 5).map((a) => (
                <AssignmentCard
                  key={a.id}
                  id={a.id}
                  title={a.title}
                  className={a.class_name}
                  exerciseCount={a.exercise_count}
                  deadline={a.deadline}
                />
              ))}
            </div>
          )}
          <button
            onClick={() => setShowAssignmentModal(true)}
            disabled={classes.length === 0}
            className="mt-3 w-full h-12 border-2 border-dashed border-green-400 text-green-700 font-medium rounded-xl hover:bg-green-100 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          >
            + Tạo bài giao mới
          </button>
        </section>
      </div>

      <CreateClassModal
        open={showClassModal}
        onClose={() => setShowClassModal(false)}
        onCreated={() => loadData()}
      />
      <CreateAssignmentModal
        open={showAssignmentModal}
        classes={classes.map((c) => ({ id: c.id, name: c.name }))}
        onClose={() => setShowAssignmentModal(false)}
        onCreated={() => loadData()}
      />
    </main>
  );
}
