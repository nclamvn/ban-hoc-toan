// MessageBubble — single chat message (bot left-aligned, student right-aligned)
'use client';

export interface ChatMessage {
  id: number | string;
  role: 'student' | 'bot';
  content_text: string;
  hint_level_used: number | null;
  step_reference: number | null;
  created_at: string;
  pending?: boolean;
  failed?: boolean;
}

interface Props {
  message: ChatMessage;
}

function formatTime(iso: string): string {
  try {
    const d = new Date(iso);
    return d.toLocaleTimeString('vi-VN', {
      hour: '2-digit',
      minute: '2-digit',
    });
  } catch {
    return '';
  }
}

export default function MessageBubble({ message }: Props) {
  const isBot = message.role === 'bot';

  if (isBot) {
    return (
      <div className="flex items-start gap-2 animate-fadeIn">
        <div className="w-8 h-8 rounded-full bg-blue-100 flex items-center justify-center text-sm flex-shrink-0 mt-1">
          📚
        </div>
        <div className="flex-1 max-w-[85%]">
          <div className="bg-gray-100 text-gray-800 rounded-2xl rounded-tl-sm px-4 py-2.5 inline-block">
            <p className="text-[15px] whitespace-pre-wrap break-words leading-snug">
              {message.content_text}
            </p>
          </div>
          <div className="flex items-center gap-2 mt-1 ml-1">
            {message.hint_level_used != null && message.hint_level_used > 0 && (
              <span className="text-[10px] font-medium text-amber-700 bg-amber-50 px-1.5 py-0.5 rounded">
                Gợi ý {message.hint_level_used}
              </span>
            )}
            <span className="text-[10px] text-gray-400">
              {formatTime(message.created_at)}
            </span>
          </div>
        </div>
      </div>
    );
  }

  // Student (right aligned)
  return (
    <div className="flex items-start justify-end animate-fadeIn">
      <div className="max-w-[85%]">
        <div
          className={`${
            message.failed
              ? 'bg-red-200 text-red-900'
              : message.pending
              ? 'bg-blue-400 text-white'
              : 'bg-blue-500 text-white'
          } rounded-2xl rounded-tr-sm px-4 py-2.5 inline-block`}
        >
          <p className="text-[15px] whitespace-pre-wrap break-words leading-snug">
            {message.content_text}
          </p>
        </div>
        <div className="flex items-center gap-2 mt-1 justify-end mr-1">
          {message.failed && (
            <span className="text-[10px] text-red-600">⚠ Gửi lỗi</span>
          )}
          <span className="text-[10px] text-gray-400">
            {formatTime(message.created_at)}
          </span>
        </div>
      </div>
    </div>
  );
}
