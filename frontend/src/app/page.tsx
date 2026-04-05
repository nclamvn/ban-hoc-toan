// Landing page — logo + 2 CTA buttons (student / teacher), mobile-first
import Link from 'next/link';

export default function Home() {
  return (
    <main className="min-h-screen bg-sky-50 flex flex-col items-center justify-center px-6 py-12">
      <div className="w-full max-w-md flex flex-col items-center text-center">
        <h1 className="text-4xl sm:text-5xl font-bold text-slate-900 mb-3">
          Bạn Học Toán 📚
        </h1>
        <p className="text-base sm:text-lg text-slate-600 mb-10">
          Trợ lý AI giúp bạn hiểu Toán, không phải chép Toán
        </p>

        <div className="w-full flex flex-col gap-4">
          <Link
            href="/student"
            className="w-full rounded-full bg-blue-600 hover:bg-blue-700 text-white font-semibold py-4 px-6 text-lg transition-colors shadow-sm"
          >
            🎒 Tôi là học sinh
          </Link>
          <Link
            href="/teacher"
            className="w-full rounded-full bg-green-600 hover:bg-green-700 text-white font-semibold py-4 px-6 text-lg transition-colors shadow-sm"
          >
            📋 Tôi là giáo viên
          </Link>
        </div>
      </div>
    </main>
  );
}
