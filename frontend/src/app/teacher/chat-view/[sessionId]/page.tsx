// Teacher chat viewer — read-only history of student chat, with resolve/reopen actions
'use client';

import { useParams, useRouter } from 'next/navigation';
import { useCallback, useEffect, useState } from 'react';
import MessageBubble, { ChatMessage } from '@/components/chat/MessageBubble';
import { api, ApiError } from '@/lib/api';
import { clearAuth, getRole, isAuthenticated } from '@/lib/auth';

interface EscalationInfo {
  id: number;
  stuck_at_step: number;
  total_steps: number;
  teacher_resolved: boolean;
  created_at: string;
}

interface TeacherChatHistory {
  student_name: string;
  class_name: string;
  exercise_content_text: string;
  exercise_difficulty: number;
  session_status: string;
  current_step: number;
  total_steps: number;
  messages: ChatMessage[];
  escalation: EscalationInfo | null;
}

export default function TeacherChatViewer() {
  const router = useRouter();
  const params = useParams();
  const sessionId = Number(params?.sessionId);

  const [data, setData] = useState<TeacherChatHistory | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get<TeacherChatHistory>(
        `/api/teacher/sessions/${sessionId}/history`
      );
      setData(res);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        clearAuth();
        router.replace('/teacher/login');
        return;
      }
      setError(
        err instanceof ApiError ? err.detail : 'Không tải được chat'
      );
    } finally {
      setLoading(false);
    }
  }, [sessionId, router]);

  useEffect(() => {
    if (!isAuthenticated() || getRole() !== 'teacher') {
      router.replace('/teacher/login');
      return;
    }
    if (sessionId) load();
  }, [router, sessionId, load]);

  async function handleAction(action: 'resolve' | 'reopen') {
    if (!data?.escalation) return;
    if (
      action === 'reopen' &&
      !confirm('Mở lại bài cho HS? HS sẽ được thử lại bước kẹt với 3 gợi ý mới.')
    )
      return;
    setBusy(true);
    try {
      await api.patch(
        `/api/teacher/escalations/${data.escalation.id}/resolve`,
        { action }
      );
      router.push('/teacher/escalations');
    } catch (err) {
      setError(
        err instanceof ApiError ? err.detail : 'Không thực hiện được'
      );
      setBusy(false);
    }
  }

  // Find stuck-point message index: last bot message with hint_level_used=3
  function isStuckMessage(m: ChatMessage, idx: number, arr: ChatMessage[]): boolean {
    if (m.role !== 'bot' || m.hint_level_used !== 3) return false;
    // Check no later bot message with hint_level_used=3 exists
    for (let i = idx + 1; i < arr.length; i++) {
      if (arr[i].role === 'bot' && arr[i].hint_level_used === 3) return false;
    }
    return true;
  }

  if (loading && !data) {
    return (
      <main className="min-h-[100dvh] flex items-center justify-center">
        <p className="text-sm text-slate-500">Đang tải...</p>
      </main>
    );
  }

  if (error && !data) {
    return (
      <main className="min-h-[100dvh] flex items-center justify-center p-4">
        <p className="text-sm text-red-600">{error}</p>
      </main>
    );
  }

  if (!data) return null;

  const showActions =
    data.escalation != null && !data.escalation.teacher_resolved;

  return (
    <main className="h-[100dvh] flex flex-col bg-white max-w-2xl mx-auto">
      {/* Header */}
      <div className="bg-green-50 border-b border-green-100 px-4 py-3 sticky top-0 z-10">
        <div className="flex items-center gap-2 mb-2">
          <button
            onClick={() => router.back()}
            className="text-green-900 text-lg"
            aria-label="Quay lại"
          >
            ←
          </button>
          <span className="text-sm font-medium text-green-900 flex-1">
            Xem chat học sinh
          </span>
        </div>
        <p className="text-sm font-semibold text-slate-900">
          {data.student_name} — {data.class_name}
        </p>
        <p className="text-xs text-slate-600 break-words">
          Bài: {data.exercise_content_text}
        </p>
        {data.escalation && (
          <p className="text-xs text-orange-600 mt-1">
            ⚠️ Kẹt bước {data.escalation.stuck_at_step}/{data.escalation.total_steps}
            {' | '}
            Gợi ý đã dùng: 3/3
          </p>
        )}
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-3 py-4 space-y-3">
        {data.messages.map((m, i) => {
          const stuck = isStuckMessage(m, i, data.messages);
          return (
            <div
              key={m.id}
              className={stuck ? 'border-l-4 border-orange-400 pl-2 py-1 -ml-2' : ''}
            >
              <MessageBubble message={m} />
              {stuck && (
                <p className="text-xs text-orange-600 font-medium ml-10 mt-1">
                  ⚠️ HS kẹt ở đây — bot đã gợi ý 3 lần
                </p>
              )}
            </div>
          );
        })}
      </div>

      {error && (
        <div className="bg-red-50 border-t border-red-200 px-4 py-2 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* Actions */}
      {showActions && (
        <div className="border-t-2 border-gray-200 bg-white p-3 flex gap-2 safe-bottom">
          <button
            onClick={() => handleAction('reopen')}
            disabled={busy}
            className="flex-1 h-11 bg-yellow-500 hover:bg-yellow-600 disabled:bg-yellow-300 text-white font-semibold rounded-lg"
          >
            Mở lại 🔄
          </button>
          <button
            onClick={() => handleAction('resolve')}
            disabled={busy}
            className="flex-1 h-11 bg-green-600 hover:bg-green-700 disabled:bg-green-300 text-white font-semibold rounded-lg"
          >
            Đã hỗ trợ ✓
          </button>
        </div>
      )}
    </main>
  );
}
