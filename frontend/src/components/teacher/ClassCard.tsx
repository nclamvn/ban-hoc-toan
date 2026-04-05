// ClassCard — shows class name, code (click to copy), student count
'use client';

import Link from 'next/link';
import { useState } from 'react';

interface Props {
  id: number;
  name: string;
  classCode: string;
  studentCount: number;
}

export default function ClassCard({ id, name, classCode, studentCount }: Props) {
  const [copied, setCopied] = useState(false);

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(classCode);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      // ignore
    }
  }

  return (
    <div className="bg-white rounded-xl border border-gray-200 p-4 flex items-center justify-between">
      <div className="flex-1 min-w-0">
        <h3 className="font-semibold text-slate-900 truncate">{name}</h3>
        <div className="flex items-center gap-3 mt-1">
          <button
            type="button"
            onClick={handleCopy}
            className="text-xs font-mono tracking-widest text-green-700 bg-green-50 px-2 py-0.5 rounded hover:bg-green-100 transition-colors"
            title="Click để copy mã lớp"
          >
            {copied ? '✓ Đã copy' : classCode}
          </button>
          <span className="text-sm text-slate-500">{studentCount} HS</span>
        </div>
      </div>
      <Link
        href={`/teacher/class/${id}`}
        className="text-slate-400 hover:text-slate-700 px-2"
        aria-label="Xem chi tiết lớp"
      >
        →
      </Link>
    </div>
  );
}
