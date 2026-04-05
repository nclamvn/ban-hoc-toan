// CreateAssignmentModal — pick class, set title/description/deadline
'use client';

import { useRouter } from 'next/navigation';
import { useState } from 'react';
import { api, ApiError } from '@/lib/api';

interface ClassOption {
  id: number;
  name: string;
}

interface CreatedAssignment {
  id: number;
}

interface Props {
  open: boolean;
  classes: ClassOption[];
  onClose: () => void;
  onCreated: () => void;
}

export default function CreateAssignmentModal({
  open,
  classes,
  onClose,
  onCreated,
}: Props) {
  const router = useRouter();
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [classId, setClassId] = useState<number | ''>('');
  const [deadline, setDeadline] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!open) return null;

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (classId === '') {
      setError('Chọn lớp nha');
      return;
    }
    setLoading(true);
    try {
      const body: Record<string, unknown> = { title, class_id: classId };
      if (description) body.description = description;
      if (deadline) body.deadline = new Date(deadline).toISOString();

      const res = await api.post<CreatedAssignment>('/api/assignments/', body);
      onCreated();
      router.push(`/teacher/assignment/${res.id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : 'Không thể tạo bài giao');
      setLoading(false);
    }
  }

  function handleClose() {
    setTitle('');
    setDescription('');
    setClassId('');
    setDeadline('');
    setError(null);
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
        <form onSubmit={handleSubmit} className="space-y-4">
          <h2 className="text-xl font-bold text-slate-900">Tạo bài giao</h2>

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Tiêu đề
            </label>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="VD: Bài tập PT bậc hai"
              minLength={2}
              maxLength={255}
              required
              className="w-full h-12 px-4 border border-gray-300 rounded-lg focus:border-green-500 focus:outline-none"
              autoFocus
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Lớp
            </label>
            <select
              value={classId}
              onChange={(e) =>
                setClassId(e.target.value ? Number(e.target.value) : '')
              }
              required
              className="w-full h-12 px-4 border border-gray-300 rounded-lg focus:border-green-500 focus:outline-none bg-white"
            >
              <option value="">-- Chọn lớp --</option>
              {classes.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Hạn nộp <span className="text-slate-400">(tuỳ chọn)</span>
            </label>
            <input
              type="datetime-local"
              value={deadline}
              onChange={(e) => setDeadline(e.target.value)}
              className="w-full h-12 px-4 border border-gray-300 rounded-lg focus:border-green-500 focus:outline-none"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Mô tả <span className="text-slate-400">(tuỳ chọn)</span>
            </label>
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              rows={3}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:border-green-500 focus:outline-none resize-none"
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
              {loading ? 'Đang tạo...' : 'Tạo bài giao'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
