// Student root — redirects based on auth state
'use client';

import { useRouter } from 'next/navigation';
import { useEffect } from 'react';
import { getRole, isAuthenticated } from '@/lib/auth';

export default function StudentRoot() {
  const router = useRouter();

  useEffect(() => {
    if (isAuthenticated() && getRole() === 'student') {
      router.replace('/student/dashboard');
    } else {
      router.replace('/student/join');
    }
  }, [router]);

  return (
    <main className="min-h-screen flex items-center justify-center">
      <p className="text-slate-500">Đang chuyển hướng...</p>
    </main>
  );
}
