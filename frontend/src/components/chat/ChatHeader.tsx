// ChatHeader — collapsible problem statement + step/hint progress indicators
'use client';

interface Props {
  contentText: string;
  currentStep: number;
  totalSteps: number;
  currentHintLevel: number;
  isExpanded: boolean;
  onToggle: () => void;
  onBack: () => void;
}

export default function ChatHeader({
  contentText,
  currentStep,
  totalSteps,
  currentHintLevel,
  isExpanded,
  onToggle,
  onBack,
}: Props) {
  return (
    <div className="bg-blue-50 border-b border-blue-100 sticky top-0 z-10">
      <div className="flex items-center gap-2 px-4 py-2">
        <button
          onClick={onBack}
          className="text-blue-900 hover:text-blue-700 px-1 text-lg"
          aria-label="Quay lại"
        >
          ←
        </button>
        <span className="text-sm font-medium text-blue-900 flex-1">
          Bạn Học Toán
        </span>
      </div>

      <div className="px-4 pb-3">
        <div className="bg-white rounded-lg p-3 border border-blue-100">
          {isExpanded && (
            <p className="text-sm text-slate-800 mb-2 break-words">
              📝 {contentText}
            </p>
          )}

          <div className="flex items-center justify-between gap-3 text-xs">
            <div className="flex items-center gap-2 flex-1 min-w-0">
              <span className="text-slate-600 whitespace-nowrap">
                Bước {currentStep}/{totalSteps}
              </span>
              <div className="flex gap-1">
                {Array.from({ length: totalSteps }).map((_, i) => (
                  <span
                    key={i}
                    className={`inline-block w-2 h-2 rounded-full ${
                      i < currentStep - 1
                        ? 'bg-blue-500'
                        : i === currentStep - 1
                        ? 'bg-blue-300'
                        : 'bg-gray-300'
                    }`}
                  />
                ))}
              </div>
              {currentHintLevel > 0 && (
                <span className="text-slate-500 ml-2">
                  Gợi ý: {currentHintLevel}/3
                </span>
              )}
            </div>
            <button
              onClick={onToggle}
              className="text-blue-600 hover:text-blue-800 font-medium whitespace-nowrap"
              aria-label={isExpanded ? 'Thu gọn' : 'Mở rộng'}
            >
              {isExpanded ? 'Thu ▲' : 'Mở ▼'}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
