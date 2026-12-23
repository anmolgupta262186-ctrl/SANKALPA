export function detectBrowserTimezone(): string {
  try {
    const resolved = Intl.DateTimeFormat().resolvedOptions().timeZone;
    return resolved && resolved.trim() ? resolved : 'Asia/Kolkata';
  } catch {
    return 'Asia/Kolkata';
  }
}

export const COMMON_TIMEZONES: string[] = [
  'Asia/Kolkata',
  'UTC',
  'America/New_York',
  'America/Los_Angeles',
  'Europe/London',
  'Europe/Berlin',
  'Asia/Singapore',
  'Asia/Tokyo',
  'Australia/Sydney',
];

export const WEEK_DAYS: Array<{ value: number; label: string }> = [
  { value: 0, label: 'Sunday' },
  { value: 1, label: 'Monday' },
  { value: 2, label: 'Tuesday' },
  { value: 3, label: 'Wednesday' },
  { value: 4, label: 'Thursday' },
  { value: 5, label: 'Friday' },
  { value: 6, label: 'Saturday' },
];

export function formatUtcTimestamp(iso: string): string {
  try {
    return new Intl.DateTimeFormat(undefined, {
      dateStyle: 'medium',
      timeStyle: 'short',
    }).format(new Date(iso));
  } catch {
    return iso;
  }
}

export function getLocalTodayIso(timeZone: string): string {
  try {
    return new Intl.DateTimeFormat('en-CA', {
      timeZone,
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
    }).format(new Date());
  } catch {
    const d = new Date();
    const y = d.getFullYear();
    const m = String(d.getMonth() + 1).padStart(2, '0');
    const day = String(d.getDate()).padStart(2, '0');
    return `${y}-${m}-${day}`;
  }
}

export function shiftIsoDate(dateStr: string, deltaDays: number): string {
  const parts = dateStr.split('-').map(Number);
  const dt = new Date(Date.UTC(parts[0] ?? 2026, (parts[1] ?? 1) - 1, (parts[2] ?? 1) + deltaDays));
  return dt.toISOString().slice(0, 10);
}

/**
 * Exact decimal-string to percentage formatter (avoids floating-point drift).
 * Examples: "0.5000" -> "50.0%", "1.0000" -> "100.0%", "0.3333" -> "33.3%", null -> "—".
 */
export function formatRateAsPercent(rate: string | null | undefined): string {
  if (rate === null || rate === undefined) return '—';
  const trimmed = rate.trim();
  if (!trimmed) return '—';
  const match = /^(\d+)(?:\.(\d+))?$/.exec(trimmed);
  if (!match) return `${trimmed}%`;
  const intPart = match[1] ?? '0';
  const fracPart = (match[2] ?? '').padEnd(4, '0').slice(0, 4);
  // Compute scaled integer representing rate * 10000 (basis points)
  const scaled = BigInt(intPart) * 10000n + BigInt(fracPart);
  // Convert to tenths of a percent with ROUND_HALF_UP: (scaled + 5) / 10
  const tenths = (scaled + 5n) / 10n;
  const wholePct = tenths / 10n;
  const decPct = tenths % 10n;
  return `${wholePct.toString()}.${decPct.toString()}%`;
}

export function formatShortDate(dateStr: string): string {
  const parts = dateStr.split('-').map(Number);
  const dt = new Date(Date.UTC(parts[0] ?? 2026, (parts[1] ?? 1) - 1, parts[2] ?? 1));
  return dt.toLocaleDateString('en-US', {
    timeZone: 'UTC',
    month: 'short',
    day: 'numeric',
  });
}

export function formatTimeShort(isoUtc: string, timeZone?: string): string {
  try {
    return new Intl.DateTimeFormat(undefined, {
      timeZone,
      hour: '2-digit',
      minute: '2-digit',
    }).format(new Date(isoUtc));
  } catch {
    return isoUtc.slice(11, 16);
  }
}
