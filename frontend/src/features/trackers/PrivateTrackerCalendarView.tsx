import { useEffect, useState } from 'react';
import { ChevronLeft, ChevronRight, ShieldAlert } from 'lucide-react';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Skeleton } from '../../components/ui/Skeleton';
import { apiClient } from '../../lib/apiClient';
import { extractErrorMessage } from '../../lib/errors';
import { resolveColorHex, type CalendarMonthRead } from '../../lib/platformTypes';

interface PrivateTrackerCalendarViewProps {
  trackerId: string;
  isPrivate: boolean;
}

export function PrivateTrackerCalendarView({
  trackerId,
  isPrivate,
}: PrivateTrackerCalendarViewProps) {
  const today = new Date();
  const [year, setYear] = useState(today.getFullYear());
  const [month, setMonth] = useState(today.getMonth() + 1);
  const [data, setData] = useState<CalendarMonthRead | null>(null);
  const [loading, setLoading] = useState(true);
  const [blurred, setBlurred] = useState(false);
  const [error, setError] = useState<{ message: string; requestId: string | null } | null>(null);

  useEffect(() => {
    if (!isPrivate) return;
    const onVisibility = () => {
      if (document.hidden) setBlurred(true);
    };
    document.addEventListener('visibilitychange', onVisibility);
    return () => document.removeEventListener('visibilitychange', onVisibility);
  }, [isPrivate]);

  useEffect(() => {
    let active = true;
    apiClient
      .getTrackerMonth(trackerId, year, month)
      .then((res) => {
        if (!active) return;
        setData(res);
        setError(null);
      })
      .catch((err) => {
        if (active) setError(extractErrorMessage(err));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [trackerId, year, month]);

  const shiftMonth = (delta: number) => {
    const d = new Date(year, month - 1 + delta, 1);
    setYear(d.getFullYear());
    setMonth(d.getMonth() + 1);
  };

  const monthLabel = new Date(year, month - 1, 1).toLocaleString('en-US', {
    month: 'long',
    year: 'numeric',
  });

  return (
    <Card className="flex flex-col gap-4 p-4">
      {isPrivate && (
        <div className="bg-score-steady/10 border-score-steady/30 flex items-start gap-2 rounded-[var(--radius-sm)] border p-3 text-xs leading-relaxed">
          <ShieldAlert className="text-score-steady mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <p className="text-text-secondary">
            <strong className="text-text-primary">Private Tracker Notice (ARD-11 / R-06):</strong>{' '}
            Excluded from Overall Calendar, Dashboard widgets, and Cmd/Ctrl+K. Uses session auth +{' '}
            <span className="font-mono">hide_private_mode</span> + backend authorization — stored in
            standard SQLite on unencrypted ext4 (not AES-256-GCM Vault encryption).
          </p>
        </div>
      )}

      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Button
            variant="secondary"
            size="sm"
            onClick={() => shiftMonth(-1)}
            aria-label="Previous month"
          >
            <ChevronLeft className="h-4 w-4" aria-hidden="true" />
          </Button>
          <h3 className="text-text-primary text-sm font-semibold">{monthLabel}</h3>
          <Button
            variant="secondary"
            size="sm"
            onClick={() => shiftMonth(1)}
            aria-label="Next month"
          >
            <ChevronRight className="h-4 w-4" aria-hidden="true" />
          </Button>
        </div>
        {isPrivate && blurred && (
          <Button variant="secondary" size="sm" onClick={() => setBlurred(false)}>
            Reveal
          </Button>
        )}
      </div>

      {error && (
        <ErrorBanner
          title="Could not load calendar"
          message={error.message}
          requestId={error.requestId}
        />
      )}

      {loading ? (
        <Skeleton className="h-48 w-full" />
      ) : data ? (
        <div
          className={`grid grid-cols-7 gap-1.5 transition-all ${blurred ? 'blur-md select-none' : ''}`}
        >
          {data.days.map((day) => {
            const bg =
              day.status_kind === 'unlogged'
                ? '#1F2631'
                : `${resolveColorHex(day.status_color_token)}33`;
            const border =
              day.status_kind === 'unlogged' ? '#252D3A' : resolveColorHex(day.status_color_token);
            return (
              <div
                key={day.record_date}
                aria-label={`${day.record_date}: ${day.status_label}`}
                title={`${day.record_date}: ${day.status_label}${day.computed_rating ? ` (${day.computed_rating}/${day.rating_scale_max})` : ''}`}
                className="flex min-h-[54px] flex-col justify-between rounded-[var(--radius-sm)] border p-1.5"
                style={{ backgroundColor: bg, borderColor: border }}
              >
                <span className="metric-value text-text-primary text-[11px]">
                  {day.record_date.slice(8)}
                </span>
                <span className="text-text-secondary truncate text-[9px]">
                  {day.computed_rating ?? day.status_label}
                </span>
              </div>
            );
          })}
        </div>
      ) : null}
    </Card>
  );
}
