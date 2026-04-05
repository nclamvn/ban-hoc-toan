// Teacher auth page — toggle between login + register forms
'use client';

import { useRouter } from 'next/navigation';
import { useState } from 'react';
import { api, ApiError } from '@/lib/api';
import { saveAuth } from '@/lib/auth';

interface AuthResponse {
  access_token: string;
  role: 'teacher';
  user: { id: number; name: string; email: string };
}

type Tab = 'login' | 'register';

export default function TeacherLoginPage() {
  const router = useRouter();
  const [tab, setTab] = useState<Tab>('login');
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function switchTab(t: Tab) {
    setTab(t);
    setError(null);
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);

    if (tab === 'register' && password !== confirmPassword) {
      setError('Mật khẩu nhập lại không khớp');
      return;
    }

    setLoading(true);
    try {
      const path =
        tab === 'login'
          ? '/api/auth/teacher/login'
          : '/api/auth/teacher/register';
      const body =
        tab === 'login' ? { email, password } : { name, email, password };
      const data = await api.post<AuthResponse>(path, body);
      saveAuth(data.access_token, 'teacher', data.user);
      router.push('/teacher/dashboard');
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
          <p className="text-sm text-slate-500 mt-1">Dành cho giáo viên</p>
        </div>

        {/* Tab switcher — underline style */}
        <div className="flex border-b border-gray-200 mb-6">
          <button
            type="button"
            onClick={() => switchTab('login')}
            className={`flex-1 pb-3 text-sm font-medium transition-colors ${
              tab === 'login'
                ? 'text-green-600 border-b-2 border-green-600 -mb-px'
                : 'text-slate-500 hover:text-slate-700'
            }`}
          >
            Đăng nhập
          </button>
          <button
            type="button"
            onClick={() => switchTab('register')}
            className={`flex-1 pb-3 text-sm font-medium transition-colors ${
              tab === 'register'
                ? 'text-green-600 border-b-2 border-green-600 -mb-px'
                : 'text-slate-500 hover:text-slate-700'
            }`}
          >
            Đăng ký
          </button>
        </div>

        <form
          onSubmit={handleSubmit}
          className="bg-white rounded-2xl shadow-md p-6 space-y-4"
        >
          {tab === 'register' && (
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">
                Họ và tên
              </label>
              <input
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Nguyễn Văn A"
                className="w-full h-12 px-4 border border-gray-300 rounded-lg focus:border-green-500 focus:outline-none text-base"
                required
                minLength={2}
                maxLength={100}
              />
            </div>
          )}

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Email
            </label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="email@truong.edu.vn"
              className="w-full h-12 px-4 border border-gray-300 rounded-lg focus:border-green-500 focus:outline-none text-base"
              required
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Mật khẩu
            </label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Tối thiểu 6 ký tự"
              className="w-full h-12 px-4 border border-gray-300 rounded-lg focus:border-green-500 focus:outline-none text-base"
              required
              minLength={6}
              maxLength={100}
            />
          </div>

          {tab === 'register' && (
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">
                Nhập lại mật khẩu
              </label>
              <input
                type="password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                className="w-full h-12 px-4 border border-gray-300 rounded-lg focus:border-green-500 focus:outline-none text-base"
                required
                minLength={6}
                maxLength={100}
              />
            </div>
          )}

          {error && <p className="text-red-500 text-sm mt-1">{error}</p>}

          <button
            type="submit"
            disabled={loading}
            className="w-full h-12 bg-green-600 hover:bg-green-700 disabled:bg-green-300 text-white font-semibold rounded-lg transition-colors"
          >
            {loading
              ? 'Đang xử lý...'
              : tab === 'login'
              ? 'Đăng nhập 📋'
              : 'Đăng ký 📋'}
          </button>
        </form>
      </div>
    </main>
  );
}
