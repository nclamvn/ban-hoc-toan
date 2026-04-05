// ChatCompletionBanner — shown when HS completes exercise
'use client';

interface Props {
  onContinue: () => void;
}

export default function ChatCompletionBanner({ onContinue }: Props) {
  return (
    <div className="bg-green-50 border-t-2 border-green-200 px-4 py-4 animate-slideDown">
      <div className="flex items-center gap-3 mb-3">
        <span className="text-2xl">🎉</span>
        <p className="text-green-800 font-semibold">
          Chúc mừng! Bạn đã hoàn thành bài này!
        </p>
      </div>
      <button
        onClick={onContinue}
        className="w-full h-11 bg-green-600 hover:bg-green-700 text-white font-semibold rounded-lg transition-colors"
      >
        Làm bài tiếp →
      </button>
    </div>
  );
}
