import { useCallback, useEffect, useState } from 'react';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Select } from '../../components/ui/Select';
import { Skeleton } from '../../components/ui/Skeleton';
import { apiClient } from '../../lib/apiClient';
import { extractErrorMessage } from '../../lib/errors';
import type { CalendarHeatmapRead, StatusPresetRead } from '../../lib/platformTypes';
import { HeatmapGrid } from './HeatmapGrid';
import { SelectedDayDetailPanel } from './SelectedDayDetailPanel';

interface YearlyHeatmapViewProps {
  selectedTrackerId: string;
  presets: StatusPresetRead[];
  todayIso: string;
  onChanged?: () => void;
}

export function YearlyHeatmapView({
  selectedTrackerId,
  presets,
  todayIso,
  onChanged,
}: YearlyHeatmapViewProps) {
  const initialYear = Number(todayIso.slice(0, 4)) || new Date().getFullYear();
  const [year, setYear] = useState(initialYear);
  const [data, setData] = useState<CalendarHeatmapRead | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ message: string; requestId: string | null } | null>(null);
  const [selectedDate, setSelectedDate] = useState<string | null>(todayIso);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiClient.getOverallHeatmap(year, selectedTrackerId || undefined);
      setData(res);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [year, selectedTrackerId]);

  useEffect(() => {
    let active = true;
    const run = async () => {
      try {
        const res = await apiClient.getOverallHeatmap(year, selectedTrackerId || undefined);
        if (!active) return;
        setData(res);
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
  }, [year, selectedTrackerId]);

  const yearOptions = data?.available_years ?? [year, year - 1];

  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <Button
            variant="secondary"
            size="sm"
            aria-label="Previous year"
            onClick={() => setYear((y) => Math.max(2000, y - 1))}
          >
            <ChevronLeft className="h-4 w-4" aria-hidden="true" />
          </Button>
          <div className="w-28">
            <Select
              label="Year"
              value={String(year)}
              onChange={(e) => setYear(Number(e.target.value))}
            >
              {yearOptions.map((y) => (
                <option key={y} value={String(y)}>
                  {y}
                </option>
              ))}
            </Select>
          </div>
          <Button
            variant="secondary"
            size="sm"
            aria-label="Next year"
            onClick={() => setYear((y) => Math.min(2100, y + 1))}
          >
            <ChevronRight className="h-4 w-4" aria-hidden="true" />
          </Button>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => {
              const curY = Number(data?.today.slice(0, 4) ?? initialYear);
              setYear(curY);
              setSelectedDate(data?.today ?? todayIso);
            }}
          >
            Today
          </Button>
        </div>

        {data && (
          <div className="flex flex-wrap items-center gap-2">
            <Badge tone="neutral">{data.total_days} days</Badge>
            {data.is_leap_year && <Badge tone="accent">Leap Year</Badge>}
            <span className="text-text-muted text-[11px]">{data.timezone}</span>
          </div>
        )}
      </div>

      {error && (
        <ErrorBanner
          title="Could not load yearly heatmap"
          message={error.message}
          requestId={error.requestId}
        />
      )}

      {data && (
        <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-3 lg:grid-cols-6">
          <div className="bg-surface border-border-subtle rounded-[var(--radius-sm)] border p-3">
            <p className="text-text-muted text-[11px]">Active Days</p>
            <p className="metric-value text-text-primary mt-0.5 text-base font-semibold">
              {data.stats.active_days}
            </p>
          </div>
          <div className="bg-surface border-border-subtle rounded-[var(--radius-sm)] border p-3">
            <p className="text-text-muted text-[11px]">Achieved</p>
            <p className="metric-value text-status-complete mt-0.5 text-base font-semibold">
              {data.stats.complete_days}
            </p>
          </div>
          <div className="bg-surface border-border-subtle rounded-[var(--radius-sm)] border p-3">
            <p className="text-text-muted text-[11px]">Partial / Mixed</p>
            <p className="metric-value text-status-partial mt-0.5 text-base font-semibold">
              {data.stats.partial_days}
            </p>
          </div>
          <div className="bg-surface border-border-subtle rounded-[var(--radius-sm)] border p-3">
            <p className="text-text-muted text-[11px]">Missed</p>
            <p className="metric-value text-status-missed mt-0.5 text-base font-semibold">
              {data.stats.missed_days}
            </p>
          </div>
          <div className="bg-surface border-border-subtle rounded-[var(--radius-sm)] border p-3">
            <p className="text-text-muted text-[11px]">Manual Marks</p>
            <p className="metric-value text-text-primary mt-0.5 text-base font-semibold">
              {data.stats.manual_mark_days}
            </p>
          </div>
          <div className="bg-surface border-border-subtle rounded-[var(--radius-sm)] border p-3">
            <p className="text-text-muted text-[11px]">Total Entries</p>
            <p className="metric-value text-text-primary mt-0.5 text-base font-semibold">
              {data.stats.total_entries}
            </p>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-12">
        <Card className="p-4 xl:col-span-8">
          {loading ? (
            <Skeleton className="h-44 w-full" />
          ) : data ? (
            <HeatmapGrid
              days={data.days}
              weekStartDay={data.week_start_day}
              today={data.today}
              selectedDate={selectedDate}
              onSelectDate={(d) => setSelectedDate(d)}
              ariaLabel={`${data.year} ${data.tracker_name ?? 'Overall'} activity heatmap`}
            />
          ) : null}
        </Card>

        <div className="xl:col-span-4">
          {selectedDate ? (
            <SelectedDayDetailPanel
              dateStr={selectedDate}
              selectedTrackerId={selectedTrackerId}
              presets={presets}
              onChanged={() => {
                void load();
                onChanged?.();
              }}
            />
          ) : (
            <Card className="p-4">
              <p className="text-text-muted text-xs">
                Select any date on the heatmap to inspect entries or set a manual mark.
              </p>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
