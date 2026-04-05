// ChatEscalationBanner — shown when exercise has been escalated to teacher
'use client';

interface Props {
  onBack: () => void;
}

export default function ChatEscalationBanner({ onBack }: Props) {
  return (
    <div className="bg-yellow-50 border-t-2 border-yellow-200 px-4 py-4 animate-slideDown">
      <div className="flex items-center gap-3 mb-3">
        <span className="text-2xl">💪</span>
        <p className="text-yellow-800 font-semibold">
          Bài này hơi khó, thầy/cô sẽ hỗ trợ bạn sớm!
        </p>
      </div>
      <button
        onClick={onBack}
        className="w-full h-11 bg-yellow-600 hover:bg-yellow-700 text-white font-semibold rounded-lg transition-colors"
      >
        Quay lại danh sách bài →
      </button>
    </div>
  );
}
