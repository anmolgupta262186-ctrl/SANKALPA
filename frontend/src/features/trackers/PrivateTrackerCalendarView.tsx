import { useEffect, useState } from 'react';
import { ChevronLeft, ChevronRight, ShieldAlert } from 'lucide-react';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Skeleton } from '../../components/ui/Skeleton';
import { apiClient } from '../../lib/apiClient';
import { extractErrorMessage } from '../../lib/errors';
import {
  resolveColorHex,
  type CalendarHeatmapRead,
  type CalendarMonthRead,
} from '../../lib/platformTypes';
import { HeatmapGrid } from '../calendar/HeatmapGrid';

interface PrivateTrackerCalendarViewProps {
  trackerId: string;
  isPrivate: boolean;
}

export function PrivateTrackerCalendarView({
  trackerId,
  isPrivate,
}: PrivateTrackerCalendarViewProps) {
  const today = new Date();
  const [mode, setMode] = useState<'month' | 'year'>('month');
  const [year, setYear] = useState(today.getFullYear());
  const [month, setMonth] = useState(today.getMonth() + 1);
  const [data, setData] = useState<CalendarMonthRead | null>(null);
  const [heatmap, setHeatmap] = useState<CalendarHeatmapRead | null>(null);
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
    const run = async () => {
      try {
        if (mode === 'month') {
          const res = await apiClient.getTrackerMonth(trackerId, year, month);
          if (!active) return;
          setData(res);
          setError(null);
        } else {
          const res = await apiClient.getTrackerHeatmap(trackerId, year);
          if (!active) return;
          setHeatmap(res);
          setError(null);
        }
      } catch (err) {
        if (active) setError(extractErrorMessage(err));
      } finally {
        if (active) setLoading(false);
      }
    };
    void run();
    return () => {
      active = false;
    };
  }, [trackerId, year, month, mode]);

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

      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Button
            variant="secondary"
            size="sm"
            onClick={() => (mode === 'month' ? shiftMonth(-1) : setYear((y) => y - 1))}
            aria-label={mode === 'month' ? 'Previous month' : 'Previous year'}
          >
            <ChevronLeft className="h-4 w-4" aria-hidden="true" />
          </Button>
          <h3 className="text-text-primary text-sm font-semibold">
            {mode === 'month' ? monthLabel : String(year)}
          </h3>
          <Button
            variant="secondary"
            size="sm"
            onClick={() => (mode === 'month' ? shiftMonth(1) : setYear((y) => y + 1))}
            aria-label={mode === 'month' ? 'Next month' : 'Next year'}
          >
            <ChevronRight className="h-4 w-4" aria-hidden="true" />
          </Button>
        </div>

        <div className="flex items-center gap-2">
          <div className="bg-surface-elevated border-border-subtle inline-flex rounded-[var(--radius-sm)] border p-0.5">
            <button
              type="button"
              onClick={() => setMode('month')}
              className={`rounded-[var(--radius-sm)] px-2.5 py-1 text-[11px] font-medium ${
                mode === 'month' ? 'bg-accent text-white' : 'text-text-secondary'
              }`}
            >
              Month
            </button>
            <button
              type="button"
              onClick={() => setMode('year')}
              className={`rounded-[var(--radius-sm)] px-2.5 py-1 text-[11px] font-medium ${
                mode === 'year' ? 'bg-accent text-white' : 'text-text-secondary'
              }`}
            >
              Year
            </button>
          </div>
          {isPrivate && blurred && (
            <Button variant="secondary" size="sm" onClick={() => setBlurred(false)}>
              Reveal
            </Button>
          )}
        </div>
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
      ) : mode === 'year' && heatmap ? (
        <div className={`transition-all ${blurred ? 'blur-md select-none' : ''}`}>
          <HeatmapGrid
            days={heatmap.days}
            weekStartDay={heatmap.week_start_day}
            today={heatmap.today}
            ariaLabel={`${heatmap.year} tracker heatmap`}
          />
        </div>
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
