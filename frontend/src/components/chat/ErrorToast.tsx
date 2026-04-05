// ErrorToast — inline error notification above the chat input
'use client';

import { useEffect } from 'react';

interface Props {
  message: string;
  onRetry?: () => void;
  onDismiss: () => void;
  autoDismissMs?: number;
}

export default function ErrorToast({
  message,
  onRetry,
  onDismiss,
  autoDismissMs = 5000,
}: Props) {
  useEffect(() => {
    if (!autoDismissMs) return;
    const t = setTimeout(onDismiss, autoDismissMs);
    return () => clearTimeout(t);
  }, [autoDismissMs, onDismiss]);

  return (
    <div className="bg-red-50 border-t border-red-200 px-4 py-3 flex items-center gap-3 animate-slideUp">
      <span className="text-red-700 text-sm flex-1">{message}</span>
      {onRetry && (
        <button
          onClick={onRetry}
          className="text-red-700 hover:text-red-900 font-semibold text-sm underline"
        >
          Thử lại
        </button>
      )}
      <button
        onClick={onDismiss}
        className="text-red-500 hover:text-red-700 text-lg leading-none"
        aria-label="Đóng"
      >
        ✕
      </button>
    </div>
  );
}
