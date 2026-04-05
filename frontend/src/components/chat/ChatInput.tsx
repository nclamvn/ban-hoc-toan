// ChatInput — bottom-docked input with send button
'use client';

import { useEffect, useRef } from 'react';

interface Props {
  value: string;
  onChange: (v: string) => void;
  onSend: () => void;
  disabled: boolean;
  isSending: boolean;
  placeholder?: string;
}

const MAX_LEN = 1000;
const WARN_LEN = 800;

export default function ChatInput({
  value,
  onChange,
  onSend,
  disabled,
  isSending,
  placeholder = 'Nhập câu trả lời...',
}: Props) {
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  // Auto-resize textarea 1-3 lines
  useEffect(() => {
    const ta = textareaRef.current;
    if (!ta) return;
    ta.style.height = 'auto';
    const scrollHeight = ta.scrollHeight;
    const maxHeight = 3 * 24 + 20; // ~3 lines
    ta.style.height = `${Math.min(scrollHeight, maxHeight)}px`;
  }, [value]);

  function handleKeyDown(e: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  }

  function handleSend() {
    const trimmed = value.trim();
    if (!trimmed || disabled || isSending) return;
    onSend();
  }

  const canSend = value.trim().length > 0 && !disabled && !isSending;
  const nearLimit = value.length >= WARN_LEN;

  return (
    <div className="bg-white border-t border-gray-200 px-3 py-2 safe-bottom">
      {nearLimit && (
        <p className="text-[10px] text-gray-500 text-right mb-1">
          {value.length}/{MAX_LEN}
        </p>
      )}
      <div className="flex items-end gap-2">
        <label htmlFor="chat-input" className="sr-only">
          Nhập câu trả lời
        </label>
        <textarea
          id="chat-input"
          ref={textareaRef}
          value={value}
          onChange={(e) => onChange(e.target.value.slice(0, MAX_LEN))}
          onKeyDown={handleKeyDown}
          placeholder={placeholder}
          disabled={disabled}
          rows={1}
          className="flex-1 border border-gray-300 rounded-full px-4 py-2.5 text-[16px] focus:border-blue-500 focus:outline-none disabled:bg-gray-100 disabled:text-gray-500 resize-none leading-snug"
        />
        <button
          type="button"
          onClick={handleSend}
          disabled={!canSend}
          aria-label="Gửi tin nhắn"
          className="h-11 px-4 bg-blue-500 hover:bg-blue-600 disabled:bg-gray-300 text-white font-semibold rounded-full transition-colors flex items-center justify-center min-w-[68px]"
        >
          {isSending ? (
            <span className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
          ) : (
            'Gửi'
          )}
        </button>
      </div>
    </div>
  );
}
