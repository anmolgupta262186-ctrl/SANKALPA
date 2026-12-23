import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router';
import { ChevronLeft, ChevronRight, Settings2, StickyNote } from 'lucide-react';
import { usePlatform } from '../../app/providers/PlatformProvider';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Select } from '../../components/ui/Select';
import { Skeleton } from '../../components/ui/Skeleton';
import { apiClient } from '../../lib/apiClient';
import { extractErrorMessage } from '../../lib/errors';
import {
  resolveColorHex,
  type CalendarMonthDay,
  type CalendarMonthRead,
  type StatusPresetRead,
} from '../../lib/platformTypes';
import { ManualMarkPopover } from './ManualMarkPopover';
import { StatusPresetManagerModal } from './StatusPresetManagerModal';

const WEEKDAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

export function CalendarPage() {
  const { standardTrackers } = usePlatform();
  const today = new Date();
  const [year, setYear] = useState(today.getFullYear());
  const [month, setMonth] = useState(today.getMonth() + 1);
  const [selectedTrackerId, setSelectedTrackerId] = useState<string>('');
  const [data, setData] = useState<CalendarMonthRead | null>(null);
  const [presets, setPresets] = useState<StatusPresetRead[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ message: string; requestId: string | null } | null>(null);

  const [markDay, setMarkDay] = useState<CalendarMonthDay | null>(null);
  const [savingMark, setSavingMark] = useState(false);
  const [markError, setMarkError] = useState<{ message: string; requestId: string | null } | null>(
    null,
  );
  const [presetsOpen, setPresetsOpen] = useState(false);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [monthData, presetData] = await Promise.all([
        selectedTrackerId
          ? apiClient.getTrackerMonth(selectedTrackerId, year, month)
          : apiClient.getOverallMonth(year, month),
        apiClient.listStatusPresets(false),
      ]);
      setData(monthData);
      setPresets(presetData);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [selectedTrackerId, year, month]);

  useEffect(() => {
    let active = true;
    const run = async () => {
      try {
        const [monthData, presetData] = await Promise.all([
          selectedTrackerId
            ? apiClient.getTrackerMonth(selectedTrackerId, year, month)
            : apiClient.getOverallMonth(year, month),
          apiClient.listStatusPresets(false),
        ]);
        if (!active) return;
        setData(monthData);
        setPresets(presetData);
        setError(null);
      } catch (err) {
        if (!active) return;
        setError(extractErrorMessage(err));
      } finally {
        if (active) setLoading(false);
      }
    };
    void run();
    return () => {
      active = false;
    };
  }, [selectedTrackerId, year, month]);

  const shiftMonth = (delta: number) => {
    const d = new Date(year, month - 1 + delta, 1);
    setYear(d.getFullYear());
    setMonth(d.getMonth() + 1);
  };

  const handleSaveMark = async (payload: { preset_id: string; notes: string | null }) => {
    if (!markDay) return;
    setSavingMark(true);
    setMarkError(null);
    try {
      if (selectedTrackerId) {
        await apiClient.upsertTrackerMark(selectedTrackerId, markDay.record_date, payload);
      } else {
        await apiClient.upsertOverallMark(markDay.record_date, payload);
      }
      setMarkDay(null);
      await loadAll();
    } catch (err) {
      setMarkError(extractErrorMessage(err));
    } finally {
      setSavingMark(false);
    }
  };

  const handleClearMark = async () => {
    if (!markDay) return;
    setSavingMark(true);
    setMarkError(null);
    try {
      if (selectedTrackerId) {
        await apiClient.deleteTrackerMark(selectedTrackerId, markDay.record_date);
      } else {
        await apiClient.deleteOverallMark(markDay.record_date);
      }
      setMarkDay(null);
      await loadAll();
    } catch (err) {
      setMarkError(extractErrorMessage(err));
    } finally {
      setSavingMark(false);
    }
  };

  const monthLabel = new Date(year, month - 1, 1).toLocaleString('en-US', {
    month: 'long',
    year: 'numeric',
  });

  // Compute Monday-first offset cells
  const firstDayJs = new Date(year, month - 1, 1).getDay();
  const leadingBlanks = (firstDayJs + 6) % 7;

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2.5">
          <Button
            variant="secondary"
            size="sm"
            onClick={() => shiftMonth(-1)}
            aria-label="Previous month"
          >
            <ChevronLeft className="h-4 w-4" aria-hidden="true" />
          </Button>
          <h2 className="text-text-primary min-w-[160px] text-center text-base font-semibold">
            {monthLabel}
          </h2>
          <Button
            variant="secondary"
            size="sm"
            onClick={() => shiftMonth(1)}
            aria-label="Next month"
          >
            <ChevronRight className="h-4 w-4" aria-hidden="true" />
          </Button>
        </div>

        <div className="flex flex-wrap items-end gap-2.5">
          <div className="w-52">
            <Select
              label="Calendar view"
              value={selectedTrackerId}
              onChange={(e) => setSelectedTrackerId(e.target.value)}
            >
              <option value="">Overall Activity (excl. private)</option>
              {standardTrackers.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.name}
                </option>
              ))}
            </Select>
          </div>
          <Button variant="secondary" size="sm" onClick={() => setPresetsOpen(true)}>
            <Settings2 className="h-3.5 w-3.5" aria-hidden="true" />
            Manage Presets
          </Button>
        </div>
      </div>

      {error && (
        <ErrorBanner
          title="Could not load calendar"
          message={error.message}
          requestId={error.requestId}
        />
      )}

      <Card className="p-4">
        <div className="text-text-muted mb-2 grid grid-cols-7 gap-2 text-center text-[11px] font-semibold uppercase">
          {WEEKDAYS.map((wd) => (
            <div key={wd}>{wd}</div>
          ))}
        </div>

        {loading ? (
          <Skeleton className="h-72 w-full" />
        ) : data ? (
          <div className="grid grid-cols-7 gap-2">
            {Array.from({ length: leadingBlanks }).map((_, i) => (
              <div key={`blank-${i}`} aria-hidden="true" />
            ))}
            {data.days.map((day) => {
              const isUnlogged = day.status_kind === 'unlogged';
              const hex = isUnlogged ? '#1F2631' : resolveColorHex(day.status_color_token);
              const bg = isUnlogged ? '#1F2631' : `${hex}26`;
              const border = isUnlogged ? '#252D3A' : hex;
              const ariaText = `${day.record_date}: ${day.status_label}${day.status_source === 'manual_mark' ? ' (manually marked)' : ''}`;
              return (
                <div
                  key={day.record_date}
                  className="flex min-h-[76px] flex-col justify-between rounded-[var(--radius-sm)] border p-2 transition-colors hover:border-accent"
                  style={{ backgroundColor: bg, borderColor: border }}
                >
                  <div className="flex items-center justify-between gap-1">
                    <button
                      type="button"
                      onClick={() => {
                        setMarkError(null);
                        setMarkDay(day);
                      }}
                      aria-label={ariaText}
                      className="metric-value text-text-primary hover:text-accent-hover text-xs font-semibold"
                    >
                      {day.record_date.slice(8)}
                    </button>
                    {day.has_notes && (
                      <StickyNote
                        className="text-text-secondary h-3 w-3 shrink-0"
                        aria-label="Has note"
                      />
                    )}
                  </div>

                  <button
                    type="button"
                    onClick={() => {
                      setMarkError(null);
                      setMarkDay(day);
                    }}
                    className="text-left"
                  >
                    <p className="text-text-primary truncate text-[10px] font-medium">
                      {day.status_label}
                    </p>
                    <p className="text-text-muted metric-value truncate text-[9px]">
                      {selectedTrackerId
                        ? day.computed_rating
                          ? `${day.computed_rating}/${day.rating_scale_max}`
                          : day.status_source === 'manual_mark'
                            ? 'Marked'
                            : ''
                        : day.scheduled_tracker_count > 0 || day.logged_tracker_count > 0
                          ? `${day.logged_tracker_count}/${day.scheduled_tracker_count}`
                          : day.status_source === 'manual_mark'
                            ? 'Marked'
                            : ''}
                    </p>
                  </button>

                  <Link
                    to={`/daily/${day.record_date}`}
                    className="text-text-muted hover:text-accent-hover text-[9px]"
                  >
                    Inspect
                  </Link>
                </div>
              );
            })}
          </div>
        ) : null}

        <div className="border-border-subtle mt-4 flex flex-wrap items-center justify-between gap-2 border-t pt-3 text-[11px] text-text-muted">
          <div className="flex flex-wrap gap-3">
            <span className="inline-flex items-center gap-1.5">
              <span className="bg-status-complete h-2.5 w-2.5 rounded-full" />
              On Track
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="bg-status-partial h-2.5 w-2.5 rounded-full" />
              Partial / Mixed
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="bg-status-missed h-2.5 w-2.5 rounded-full" />
              Missed
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="bg-status-unlogged border-border-default h-2.5 w-2.5 rounded-full border" />
              Unlogged (Not Missed)
            </span>
          </div>
          <span>Year heatmap &amp; Weekly matrix arrive in M3.</span>
        </div>
      </Card>

      <ManualMarkPopover
        isOpen={Boolean(markDay)}
        dateStr={markDay?.record_date ?? ''}
        presets={presets}
        existingMark={markDay?.manual_mark ?? null}
        saving={savingMark}
        error={markError}
        onClose={() => setMarkDay(null)}
        onSave={(p) => void handleSaveMark(p)}
        onClear={() => void handleClearMark()}
      />

      <StatusPresetManagerModal
        isOpen={presetsOpen}
        presets={presets}
        onClose={() => setPresetsOpen(false)}
        onChanged={() => void loadAll()}
      />
    </div>
  );
}
