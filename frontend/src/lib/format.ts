// Date formatting helpers — localize to Vietnamese user's locale
export function formatDeadline(iso: string | null): string {
  if (!iso) return 'Không có hạn';
  const d = new Date(iso);
  const now = new Date();
  const sameYear = d.getFullYear() === now.getFullYear();
  const day = String(d.getDate()).padStart(2, '0');
  const month = String(d.getMonth() + 1).padStart(2, '0');
  return sameYear ? `${day}/${month}` : `${day}/${month}/${d.getFullYear()}`;
}

export function isOverdue(iso: string | null): boolean {
  if (!iso) return false;
  return new Date(iso) < new Date();
}
