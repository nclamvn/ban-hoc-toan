// Auth utilities — token storage in localStorage (MVP)

export type Role = 'teacher' | 'student';

const TOKEN_KEY = 'bht_token';
const ROLE_KEY = 'bht_role';
const USER_KEY = 'bht_user';

function isBrowser(): boolean {
  return typeof window !== 'undefined';
}

export function saveAuth(token: string, role: Role, user: unknown): void {
  if (!isBrowser()) return;
  localStorage.setItem(TOKEN_KEY, token);
  localStorage.setItem(ROLE_KEY, role);
  localStorage.setItem(USER_KEY, JSON.stringify(user));
}

export function getToken(): string | null {
  if (!isBrowser()) return null;
  return localStorage.getItem(TOKEN_KEY);
}

export function getRole(): Role | null {
  if (!isBrowser()) return null;
  return localStorage.getItem(ROLE_KEY) as Role | null;
}

export function getUser<T = unknown>(): T | null {
  if (!isBrowser()) return null;
  const raw = localStorage.getItem(USER_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as T;
  } catch {
    return null;
  }
}

export function clearAuth(): void {
  if (!isBrowser()) return;
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(ROLE_KEY);
  localStorage.removeItem(USER_KEY);
}

export function isAuthenticated(): boolean {
  return getToken() !== null;
}
