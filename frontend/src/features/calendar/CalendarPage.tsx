import { useCallback, useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router';
import { ChevronLeft, ChevronRight, Settings2, StickyNote } from 'lucide-react';
import { usePlatform } from '../../app/providers/PlatformProvider';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Select } from '../../components/ui/Select';
import { Skeleton } from '../../components/ui/Skeleton';
import { apiClient } from '../../lib/apiClient';
import { extractErrorMessage } from '../../lib/errors';
import { getLocalTodayIso } from '../../lib/format';
import {
  resolveColorHex,
  type CalendarMonthDay,
  type CalendarMonthRead,
  type StatusPresetRead,
} from '../../lib/platformTypes';
import { SelectedDayDetailPanel } from './SelectedDayDetailPanel';
import { StatusPresetManagerModal } from './StatusPresetManagerModal';
import { WeeklyMatrixView } from './WeeklyMatrixView';
import { YearlyHeatmapView } from './YearlyHeatmapView';

const WEEKDAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
type CalendarViewMode = 'month' | 'year' | 'week';

function normalizeView(raw: string | null): CalendarViewMode {
  if (raw === 'year' || raw === 'week') return raw;
  return 'month';
}

export function CalendarPage() {
  const { standardTrackers, userTimezone } = usePlatform();
  const [searchParams, setSearchParams] = useSearchParams();
  const viewMode = normalizeView(searchParams.get('view'));
  const todayIso = getLocalTodayIso(userTimezone);
  const initYear = Number(todayIso.slice(0, 4)) || new Date().getFullYear();
  const initMonth = Number(todayIso.slice(5, 7)) || new Date().getMonth() + 1;

  const [year, setYear] = useState(initYear);
  const [month, setMonth] = useState(initMonth);
  const [selectedTrackerId, setSelectedTrackerId] = useState<string>('');
  const [data, setData] = useState<CalendarMonthRead | null>(null);
  const [presets, setPresets] = useState<StatusPresetRead[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ message: string; requestId: string | null } | null>(null);

  const [selectedDay, setSelectedDay] = useState<CalendarMonthDay | null>(null);
  const [presetsOpen, setPresetsOpen] = useState(false);

  const setViewMode = (mode: CalendarViewMode) => {
    const next = new URLSearchParams(searchParams);
    if (mode === 'month') next.delete('view');
    else next.set('view', mode);
    setSearchParams(next, { replace: true });
  };

  const loadPresets = useCallback(async () => {
    try {
      const presetData = await apiClient.listStatusPresets(false);
      setPresets(presetData);
    } catch {
      // Handled by main loaders
    }
  }, []);

  const loadMonth = useCallback(async () => {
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
      setSelectedDay((prev) =>
        prev ? (monthData.days.find((d) => d.record_date === prev.record_date) ?? null) : null,
      );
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
        if (viewMode === 'month') {
          const [monthData, presetData] = await Promise.all([
            selectedTrackerId
              ? apiClient.getTrackerMonth(selectedTrackerId, year, month)
              : apiClient.getOverallMonth(year, month),
            apiClient.listStatusPresets(false),
          ]);
          if (!active) return;
          setData(monthData);
          setPresets(presetData);
          setSelectedDay((prev) =>
            prev ? (monthData.days.find((d) => d.record_date === prev.record_date) ?? null) : null,
          );
          setError(null);
        } else {
          const presetData = await apiClient.listStatusPresets(false);
          if (!active) return;
          setPresets(presetData);
        }
      } catch (err) {
        if (!active) return;
        if (viewMode === 'month') setError(extractErrorMessage(err));
      } finally {
        if (active && viewMode === 'month') setLoading(false);
      }
    };
    void run();
    return () => {
      active = false;
    };
  }, [viewMode, selectedTrackerId, year, month]);

  const shiftMonth = (delta: number) => {
    const d = new Date(year, month - 1 + delta, 1);
    setYear(d.getFullYear());
    setMonth(d.getMonth() + 1);
    setSelectedDay(null);
  };

  const jumpToToday = () => {
    const curToday = data?.today ?? todayIso;
    setYear(Number(curToday.slice(0, 4)));
    setMonth(Number(curToday.slice(5, 7)));
  };

  const monthLabel = new Date(year, month - 1, 1).toLocaleString('en-US', {
    month: 'long',
    year: 'numeric',
  });
  const effectiveToday = data?.today ?? todayIso;

  // Compute Monday-first offset cells
  const firstDayJs = new Date(year, month - 1, 1).getDay();
  const leadingBlanks = (firstDayJs + 6) % 7;

  return (
    <div className="flex flex-col gap-5">
      {/* Top toolbar: view tabs + tracker filter + presets */}
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div
          role="tablist"
          aria-label="Calendar view mode"
          className="bg-surface border-border-default inline-flex rounded-[var(--radius-sm)] border p-1"
        >
          {(
            [
              { key: 'month', label: 'Month' },
              { key: 'year', label: 'Year' },
              { key: 'week', label: 'Week' },
            ] as const
          ).map((tab) => {
            const active = viewMode === tab.key;
            return (
              <button
                key={tab.key}
                type="button"
                role="tab"
                aria-selected={active}
                onClick={() => setViewMode(tab.key)}
                className={`rounded-[var(--radius-sm)] px-3.5 py-1.5 text-xs font-medium transition-colors ${
                  active
                    ? 'bg-accent text-white'
                    : 'text-text-secondary hover:bg-surface-hover hover:text-text-primary'
                }`}
              >
                {tab.label}
              </button>
            );
          })}
        </div>

        <div className="flex w-full flex-wrap items-end gap-2.5 sm:w-auto">
          <div className="w-full min-w-[240px] sm:w-72">
            <Select
              label="Calendar view"
              value={selectedTrackerId}
              onChange={(e) => {
                setSelectedTrackerId(e.target.value);
                setSelectedDay(null);
              }}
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

      {viewMode === 'year' && (
        <YearlyHeatmapView
          selectedTrackerId={selectedTrackerId}
          presets={presets}
          todayIso={effectiveToday}
        />
      )}

      {viewMode === 'week' && (
        <WeeklyMatrixView
          presets={presets}
          todayIso={effectiveToday}
          selectedTrackerId={selectedTrackerId}
        />
      )}

      {viewMode === 'month' && (
        <>
          <div className="flex flex-wrap items-center justify-between gap-2.5">
            <div className="flex flex-wrap items-center gap-2">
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
              <Button variant="ghost" size="sm" onClick={jumpToToday}>
                Today
              </Button>
            </div>
            {data?.timezone && <span className="text-text-muted text-[11px]">{data.timezone}</span>}
          </div>

          {error && (
            <ErrorBanner
              title="Could not load calendar"
              message={error.message}
              requestId={error.requestId}
            />
          )}

          <div className="grid grid-cols-1 gap-4 xl:grid-cols-12">
            <Card className={`p-3 sm:p-4 ${selectedDay ? 'xl:col-span-8' : 'xl:col-span-12'}`}>
              <div className="text-text-muted mb-2 grid grid-cols-7 gap-1 text-center text-[10px] font-semibold uppercase sm:gap-2 sm:text-[11px]">
                {WEEKDAYS.map((wd) => (
                  <div key={wd}>{wd}</div>
                ))}
              </div>

              {loading ? (
                <Skeleton className="h-72 w-full" />
              ) : data ? (
                <div className="grid grid-cols-7 gap-1 sm:gap-2">
                  {Array.from({ length: leadingBlanks }).map((_, i) => (
                    <div key={`blank-${i}`} aria-hidden="true" />
                  ))}
                  {data.days.map((day) => {
                    const isUnlogged = day.status_kind === 'unlogged';
                    const isToday = day.record_date === effectiveToday;
                    const isSelected = selectedDay?.record_date === day.record_date;
                    const hex = isUnlogged ? '#1F2631' : resolveColorHex(day.status_color_token);
                    const bg = isUnlogged ? '#1F2631' : `${hex}26`;
                    const border = isUnlogged ? '#252D3A' : hex;
                    const entryCount = day.entry_count ?? 0;
                    const ariaText = `${day.record_date}: ${day.status_label}${day.status_source === 'manual_mark' ? ' (manually marked)' : ''}${entryCount > 0 ? `, ${entryCount} entries` : ''}`;
                    return (
                      <div
                        key={day.record_date}
                        className={`flex min-h-[60px] flex-col justify-between rounded-[var(--radius-sm)] border p-1.5 transition-colors hover:border-accent sm:min-h-[78px] sm:p-2 ${
                          isSelected
                            ? 'ring-text-primary ring-2'
                            : isToday
                              ? 'ring-accent-hover ring-1'
                              : ''
                        }`}
                        style={{ backgroundColor: bg, borderColor: border }}
                      >
                        <div className="flex items-center justify-between gap-1">
                          <button
                            type="button"
                            onClick={() => setSelectedDay(day)}
                            aria-label={ariaText}
                            className={`metric-value hover:text-accent-hover text-[11px] font-semibold sm:text-xs ${
                              isToday ? 'text-accent-hover' : 'text-text-primary'
                            }`}
                          >
                            {day.record_date.slice(8)}
                          </button>
                          <div className="flex items-center gap-0.5">
                            {day.has_notes && (
                              <StickyNote
                                className="text-text-secondary h-2.5 w-2.5 shrink-0 sm:h-3 sm:w-3"
                                aria-label="Has note"
                              />
                            )}
                          </div>
                        </div>

                        <button
                          type="button"
                          onClick={() => setSelectedDay(day)}
                          className="text-left"
                        >
                          <p className="text-text-primary hidden truncate text-[10px] font-medium sm:block">
                            {day.status_label}
                          </p>
                          <p className="text-text-muted metric-value truncate text-[9px]">
                            {selectedTrackerId
                              ? day.computed_rating
                                ? `${day.computed_rating}/${day.rating_scale_max}`
                                : entryCount > 1
                                  ? `${entryCount} entries`
                                  : day.status_source === 'manual_mark'
                                    ? 'Marked'
                                    : ''
                              : day.scheduled_tracker_count > 0 || day.logged_tracker_count > 0
                                ? `${day.logged_tracker_count}/${day.scheduled_tracker_count}${entryCount > day.logged_tracker_count ? ` (${entryCount})` : ''}`
                                : day.status_source === 'manual_mark'
                                  ? 'Marked'
                                  : ''}
                          </p>
                        </button>

                        <Link
                          to={`/daily/${day.record_date}`}
                          className="text-text-muted hover:text-accent-hover hidden text-[9px] sm:inline"
                        >
                          Inspect
                        </Link>
                      </div>
                    );
                  })}
                </div>
              ) : null}

              <div className="border-border-subtle text-text-muted mt-4 flex flex-wrap items-center justify-between gap-2 border-t pt-3 text-[11px]">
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
                    <span className="bg-status-neutral h-2.5 w-2.5 rounded-full" />
                    Rest / Exempt
                  </span>
                  <span className="inline-flex items-center gap-1.5">
                    <span className="bg-status-unlogged border-border-default h-2.5 w-2.5 rounded-full border" />
                    Unlogged (Not Missed)
                  </span>
                </div>
                <span className="text-text-muted">Click any day for details &amp; quick mark.</span>
              </div>
            </Card>

            {selectedDay && (
              <div className="xl:col-span-4">
                <SelectedDayDetailPanel
                  dateStr={selectedDay.record_date}
                  selectedTrackerId={selectedTrackerId}
                  presets={presets}
                  existingTrackerMark={selectedTrackerId ? selectedDay.manual_mark : null}
                  onClose={() => setSelectedDay(null)}
                  onChanged={() => void loadMonth()}
                />
              </div>
            )}
          </div>
        </>
      )}

      <StatusPresetManagerModal
        isOpen={presetsOpen}
        presets={presets}
        onClose={() => setPresetsOpen(false)}
        onChanged={() => {
          if (viewMode === 'month') void loadMonth();
          else void loadPresets();
        }}
      />
    </div>
  );
}
