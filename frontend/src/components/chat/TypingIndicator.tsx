// TypingIndicator — 3 bouncing dots shown while bot is responding
'use client';

interface Props {
  visible: boolean;
}

export default function TypingIndicator({ visible }: Props) {
  if (!visible) return null;
  return (
    <div className="flex items-start gap-2 animate-fadeIn">
      <div className="w-8 h-8 rounded-full bg-blue-100 flex items-center justify-center text-sm flex-shrink-0 mt-1">
        📚
      </div>
      <div className="bg-gray-100 rounded-2xl rounded-tl-sm px-4 py-3">
        <div className="flex gap-1">
          <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce-dot" />
          <span
            className="w-2 h-2 bg-gray-400 rounded-full animate-bounce-dot"
            style={{ animationDelay: '0.15s' }}
          />
          <span
            className="w-2 h-2 bg-gray-400 rounded-full animate-bounce-dot"
            style={{ animationDelay: '0.3s' }}
          />
        </div>
      </div>
    </div>
  );
}
