// CreateClassModal — form to create class, then show class_code prominently
'use client';

import { useState } from 'react';
import { api, ApiError } from '@/lib/api';

interface CreatedClass {
  id: number;
  name: string;
  class_code: string;
  student_count: number;
  created_at: string;
}

interface Props {
  open: boolean;
  onClose: () => void;
  onCreated: (c: CreatedClass) => void;
}

export default function CreateClassModal({ open, onClose, onCreated }: Props) {
  const [name, setName] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [created, setCreated] = useState<CreatedClass | null>(null);
  const [copied, setCopied] = useState(false);

  if (!open) return null;

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const c = await api.post<CreatedClass>('/api/classes/', { name });
      setCreated(c);
      onCreated(c);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : 'Không thể tạo lớp');
    } finally {
      setLoading(false);
    }
  }

  async function handleCopy() {
    if (!created) return;
    try {
      await navigator.clipboard.writeText(created.class_code);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      // ignore
    }
  }

  function handleClose() {
    setName('');
    setError(null);
    setCreated(null);
    setCopied(false);
    onClose();
  }

  return (
    <div
      className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 p-4"
      onClick={handleClose}
    >
      <div
        className="bg-white rounded-2xl p-6 w-full max-w-md shadow-xl"
        onClick={(e) => e.stopPropagation()}
      >
        {!created ? (
          <form onSubmit={handleSubmit} className="space-y-4">
            <h2 className="text-xl font-bold text-slate-900">Tạo lớp mới</h2>
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">
                Tên lớp
              </label>
              <input
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="VD: Lớp 10A3"
                minLength={2}
                maxLength={100}
                required
                className="w-full h-12 px-4 border border-gray-300 rounded-lg focus:border-green-500 focus:outline-none"
                autoFocus
              />
            </div>
            {error && <p className="text-red-500 text-sm">{error}</p>}
            <div className="flex gap-3">
              <button
                type="button"
                onClick={handleClose}
                className="flex-1 h-12 border border-gray-300 rounded-lg text-slate-700 font-medium hover:bg-gray-50"
              >
                Huỷ
              </button>
              <button
                type="submit"
                disabled={loading}
                className="flex-1 h-12 bg-green-600 hover:bg-green-700 disabled:bg-green-300 text-white font-semibold rounded-lg"
              >
                {loading ? 'Đang tạo...' : 'Tạo lớp'}
              </button>
            </div>
          </form>
        ) : (
          <div className="text-center space-y-4">
            <h2 className="text-xl font-bold text-slate-900">Đã tạo lớp!</h2>
            <p className="text-sm text-slate-600">
              Chia sẻ mã này cho học sinh để các em join lớp
            </p>
            <button
              type="button"
              onClick={handleCopy}
              className="w-full py-6 bg-green-50 hover:bg-green-100 rounded-xl font-mono text-3xl tracking-widest text-green-700 border-2 border-green-200 transition-colors"
            >
              {copied ? '✓ Đã copy!' : created.class_code}
            </button>
            <button
              type="button"
              onClick={handleClose}
              className="w-full h-12 bg-green-600 hover:bg-green-700 text-white font-semibold rounded-lg"
            >
              Xong
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
