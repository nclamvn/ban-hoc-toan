// Teacher root — redirects based on auth state
'use client';

import { useRouter } from 'next/navigation';
import { useEffect } from 'react';
import { getRole, isAuthenticated } from '@/lib/auth';

export default function TeacherRoot() {
  const router = useRouter();

  useEffect(() => {
    if (isAuthenticated() && getRole() === 'teacher') {
      router.replace('/teacher/dashboard');
    } else {
      router.replace('/teacher/login');
    }
  }, [router]);

  return (
    <main className="min-h-screen flex items-center justify-center">
      <p className="text-slate-500">Đang chuyển hướng...</p>
    </main>
  );
}
