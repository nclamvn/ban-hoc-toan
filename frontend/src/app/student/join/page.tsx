// Student join page — enter class code + name, get JWT, redirect to dashboard
'use client';

import { useRouter } from 'next/navigation';
import { useState } from 'react';
import { api, ApiError } from '@/lib/api';
import { saveAuth } from '@/lib/auth';

interface JoinResponse {
  access_token: string;
  role: 'student';
  user: { id: number; display_name: string; class_id: number; class_name: string };
}

export default function StudentJoinPage() {
  const router = useRouter();
  const [classCode, setClassCode] = useState('');
  const [displayName, setDisplayName] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const data = await api.post<JoinResponse>('/api/auth/student/join', {
        class_code: classCode,
        display_name: displayName,
      });
      saveAuth(data.access_token, 'student', data.user);
      router.push('/student/dashboard');
    } catch (err) {
      if (err instanceof ApiError) setError(err.detail);
      else setError('Không thể kết nối. Thử lại nhé.');
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="min-h-screen bg-white flex items-center justify-center px-4 py-12">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <h1 className="text-3xl font-bold text-slate-900">Bạn Học Toán 📚</h1>
          <p className="text-sm text-slate-500 mt-1">Nhập mã lớp để bắt đầu</p>
        </div>

        <form
          onSubmit={handleSubmit}
          className="bg-white rounded-2xl shadow-md p-6 space-y-4"
        >
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Mã lớp
            </label>
            <input
              type="text"
              value={classCode}
              onChange={(e) => setClassCode(e.target.value.toUpperCase())}
              placeholder="VD: ABC123"
              maxLength={6}
              autoCapitalize="characters"
              className="w-full h-12 px-4 border border-gray-300 rounded-lg focus:border-blue-500 focus:outline-none text-base uppercase tracking-wider"
              required
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Tên của bạn
            </label>
            <input
              type="text"
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
              placeholder="VD: Minh"
              maxLength={50}
              className="w-full h-12 px-4 border border-gray-300 rounded-lg focus:border-blue-500 focus:outline-none text-base"
              required
            />
          </div>

          {error && <p className="text-red-500 text-sm mt-1">{error}</p>}

          <button
            type="submit"
            disabled={loading}
            className="w-full h-12 bg-blue-600 hover:bg-blue-700 disabled:bg-blue-300 text-white font-semibold rounded-lg transition-colors"
          >
            {loading ? 'Đang vào lớp...' : 'Vào lớp 🎒'}
          </button>
        </form>
      </div>
    </main>
  );
}
