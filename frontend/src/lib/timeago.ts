// Relative time formatter — Vietnamese
export function timeAgo(date: Date | string): string {
  const d = typeof date === 'string' ? new Date(date) : date;
  const now = new Date();
  const diffMs = now.getTime() - d.getTime();
  const diffMin = Math.floor(diffMs / 60_000);
  const diffHr = Math.floor(diffMin / 60);
  const diffDay = Math.floor(diffHr / 24);

  if (diffMin < 1) return 'vừa xong';
  if (diffMin < 60) return `${diffMin} phút trước`;
  if (diffHr < 24) return `${diffHr} giờ trước`;
  if (diffDay === 1) return 'hôm qua';
  if (diffDay < 7) return `${diffDay} ngày trước`;

  // Absolute date
  const day = String(d.getDate()).padStart(2, '0');
  const month = String(d.getMonth() + 1).padStart(2, '0');
  return `${day}/${month}/${d.getFullYear()}`;
}

export function timeAgoColor(date: Date | string): string {
  const d = typeof date === 'string' ? new Date(date) : date;
  const diffHr = (new Date().getTime() - d.getTime()) / 3_600_000;
  if (diffHr < 1) return 'text-red-600';
  if (diffHr < 24) return 'text-orange-500';
  return 'text-gray-500';
}
