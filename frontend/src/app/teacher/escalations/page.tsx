// Teacher escalations list page — with resolve/reopen filters
'use client';

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useCallback, useEffect, useState } from 'react';
import EscalationCard, {
  Escalation,
} from '@/components/teacher/EscalationCard';
import { api, ApiError } from '@/lib/api';
import { clearAuth, getRole, isAuthenticated } from '@/lib/auth';

type FilterResolved = 'all' | 'unresolved' | 'resolved';

export default function EscalationsPage() {
  const router = useRouter();
  const [filter, setFilter] = useState<FilterResolved>('unresolved');
  const [escalations, setEscalations] = useState<Escalation[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<number | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const resolvedParam =
        filter === 'all' ? '' : `?resolved=${filter === 'resolved'}`;
      const res = await api.get<{
        escalations: Escalation[];
        total_unresolved: number;
      }>(`/api/teacher/escalations${resolvedParam}`);
      setEscalations(res.escalations);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        clearAuth();
        router.replace('/teacher/login');
        return;
      }
      setError('Không tải được danh sách');
    } finally {
      setLoading(false);
    }
  }, [filter, router]);

  useEffect(() => {
    if (!isAuthenticated() || getRole() !== 'teacher') {
      router.replace('/teacher/login');
      return;
    }
    load();
  }, [router, load]);

  async function handleAction(id: number, action: 'resolve' | 'reopen') {
    setBusyId(id);
    try {
      await api.patch(`/api/teacher/escalations/${id}/resolve`, { action });
      await load();
    } catch (err) {
      setError(
        err instanceof ApiError ? err.detail : 'Không thực hiện được'
      );
    } finally {
      setBusyId(null);
    }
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
          <h1 className="text-xl font-bold text-slate-900 flex-1">
            HS cần hỗ trợ
          </h1>
        </div>

        <div className="mb-4 flex gap-2">
          {(['unresolved', 'resolved', 'all'] as FilterResolved[]).map((f) => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className={`h-9 px-3 text-sm rounded-lg font-medium transition-colors ${
                filter === f
                  ? 'bg-green-600 text-white'
                  : 'bg-white text-slate-700 border border-gray-200 hover:bg-gray-50'
              }`}
            >
              {f === 'unresolved'
                ? 'Chưa xử lý'
                : f === 'resolved'
                ? 'Đã xử lý'
                : 'Tất cả'}
            </button>
          ))}
        </div>

        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 p-3 rounded-lg mb-4 text-sm">
            {error}
          </div>
        )}

        {loading && escalations.length === 0 ? (
          <p className="text-sm text-slate-500">Đang tải...</p>
        ) : escalations.length === 0 ? (
          <p className="text-sm text-slate-500 bg-white rounded-xl p-4 border border-gray-200">
            {filter === 'unresolved'
              ? 'Không có HS nào cần hỗ trợ 🎉'
              : 'Chưa có dữ liệu'}
          </p>
        ) : (
          <div className="space-y-3">
            {escalations.map((e) => (
              <EscalationCard
                key={e.id}
                escalation={e}
                onResolve={(id) => handleAction(id, 'resolve')}
                onReopen={(id) => handleAction(id, 'reopen')}
                busy={busyId === e.id}
              />
            ))}
          </div>
        )}
      </div>
    </main>
  );
}
