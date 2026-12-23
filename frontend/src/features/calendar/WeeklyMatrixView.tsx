import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router';
import { Check, ChevronLeft, ChevronRight, Minus, X } from 'lucide-react';
import { usePlatform } from '../../app/providers/PlatformProvider';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { EmptyState } from '../../components/ui/EmptyState';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Select } from '../../components/ui/Select';
import { Skeleton } from '../../components/ui/Skeleton';
import { apiClient } from '../../lib/apiClient';
import { extractErrorMessage } from '../../lib/errors';
import { formatShortDate, shiftIsoDate } from '../../lib/format';
import {
  resolveColorHex,
  type CalendarWeekCell,
  type CalendarWeekRead,
  type StatusPresetRead,
} from '../../lib/platformTypes';
import { WeeklyCellModal } from './WeeklyCellModal';

const WEEKDAY_SHORT = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

interface WeeklyMatrixViewProps {
  presets: StatusPresetRead[];
  todayIso: string;
  selectedTrackerId?: string;
}

function getCellVisual(cell: CalendarWeekCell): {
  bg: string;
  border: string;
  symbol: 'check' | 'partial' | 'missed' | 'neutral' | 'unlogged';
} {
  if (cell.status_kind === 'complete') {
    const hex = resolveColorHex(cell.status_color_token);
    return { bg: `${hex}28`, border: hex, symbol: 'check' };
  }
  if (cell.status_kind === 'partial') {
    const hex = resolveColorHex(cell.status_color_token);
    return { bg: `${hex}28`, border: hex, symbol: 'partial' };
  }
  if (cell.status_kind === 'missed') {
    const hex = resolveColorHex(cell.status_color_token);
    return { bg: `${hex}26`, border: hex, symbol: 'missed' };
  }
  if (cell.status_kind === 'neutral') {
    return { bg: '#47556933', border: '#64748b', symbol: 'neutral' };
  }
  return { bg: '#1F2631', border: '#252D3A', symbol: 'unlogged' };
}

function CellIcon({ symbol }: { symbol: ReturnType<typeof getCellVisual>['symbol'] }) {
  if (symbol === 'check') return <Check className="text-status-complete h-3.5 w-3.5" />;
  if (symbol === 'missed') return <X className="text-status-missed h-3.5 w-3.5" />;
  if (symbol === 'partial') return <Minus className="text-status-partial h-3.5 w-3.5" />;
  if (symbol === 'neutral') return <Minus className="text-text-muted h-3.5 w-3.5" />;
  return <span className="text-text-muted text-[10px]">—</span>;
}

export function WeeklyMatrixView({
  presets,
  todayIso,
  selectedTrackerId = '',
}: WeeklyMatrixViewProps) {
  const { workspaces, openAddTracker } = usePlatform();
  const [anchorDate, setAnchorDate] = useState(todayIso);
  const [includeArchived, setIncludeArchived] = useState(false);
  const [workspaceFilter, setWorkspaceFilter] = useState('');
  const [data, setData] = useState<CalendarWeekRead | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ message: string; requestId: string | null } | null>(null);
  const [activeCell, setActiveCell] = useState<{
    trackerId: string;
    trackerName: string;
    dateStr: string;
  } | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiClient.getWeekMatrix(anchorDate, includeArchived);
      setData(res);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [anchorDate, includeArchived]);

  useEffect(() => {
    let active = true;
    const run = async () => {
      try {
        const res = await apiClient.getWeekMatrix(anchorDate, includeArchived);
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
  }, [anchorDate, includeArchived]);

  const filteredRows = useMemo(() => {
    if (!data) return [];
    return data.rows.filter((row) => {
      if (selectedTrackerId && row.tracker_id !== selectedTrackerId) return false;
      if (workspaceFilter === '__standalone' && row.workspace_id !== null) return false;
      if (
        workspaceFilter &&
        workspaceFilter !== '__standalone' &&
        row.workspace_id !== workspaceFilter
      )
        return false;
      return true;
    });
  }, [data, selectedTrackerId, workspaceFilter]);

  const weekLabel = data
    ? `${formatShortDate(data.start_date)} – ${formatShortDate(data.end_date)}, ${data.end_date.slice(0, 4)}`
    : anchorDate;

  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <Button
            variant="secondary"
            size="sm"
            aria-label="Previous week"
            onClick={() => setAnchorDate((d) => shiftIsoDate(d, -7))}
          >
            <ChevronLeft className="h-4 w-4" aria-hidden="true" />
          </Button>
          <h3 className="metric-value text-text-primary min-w-[180px] text-center text-sm font-semibold">
            {weekLabel}
          </h3>
          <Button
            variant="secondary"
            size="sm"
            aria-label="Next week"
            onClick={() => setAnchorDate((d) => shiftIsoDate(d, 7))}
          >
            <ChevronRight className="h-4 w-4" aria-hidden="true" />
          </Button>
          <Button variant="ghost" size="sm" onClick={() => setAnchorDate(data?.today ?? todayIso)}>
            Today
          </Button>
        </div>

        <div className="flex flex-wrap items-end gap-3">
          {workspaces.length > 0 && (
            <div className="w-44">
              <Select
                label="Workspace"
                value={workspaceFilter}
                onChange={(e) => setWorkspaceFilter(e.target.value)}
              >
                <option value="">All workspaces</option>
                <option value="__standalone">Standalone</option>
                {workspaces.map((ws) => (
                  <option key={ws.id} value={ws.id}>
                    {ws.name}
                  </option>
                ))}
              </Select>
            </div>
          )}
          <label className="text-text-secondary inline-flex h-9 cursor-pointer items-center gap-2 text-xs">
            <input
              type="checkbox"
              checked={includeArchived}
              onChange={(e) => setIncludeArchived(e.target.checked)}
              className="accent-accent"
            />
            Show archived
          </label>
        </div>
      </div>

      {error && (
        <ErrorBanner
          title="Could not load weekly matrix"
          message={error.message}
          requestId={error.requestId}
        />
      )}

      {loading ? (
        <Skeleton className="h-56 w-full" />
      ) : !data || filteredRows.length === 0 ? (
        <EmptyState
          title="No trackers in weekly view"
          description={
            selectedTrackerId || workspaceFilter
              ? 'No active trackers match the selected filter. Clear filters to view all standard trackers.'
              : 'Add a standard tracker to start tracking your week Monday through Sunday. Private trackers stay isolated in their own tab.'
          }
          action={
            !selectedTrackerId && !workspaceFilter ? (
              <Button variant="primary" size="sm" onClick={openAddTracker}>
                Add Tracker
              </Button>
            ) : undefined
          }
        />
      ) : (
        <Card className="p-4">
          {/* Desktop / Tablet Matrix Table */}
          <div className="hidden overflow-x-auto sm:block">
            <table className="w-full border-collapse text-left text-xs">
              <thead>
                <tr className="border-border-subtle border-b">
                  <th className="bg-surface text-text-muted sticky left-0 z-10 min-w-[180px] pr-3 pb-2.5 font-medium">
                    Tracker
                  </th>
                  {data.days.map((dh) => (
                    <th key={dh.record_date} className="min-w-[82px] px-1 pb-2.5 text-center">
                      <Link
                        to={`/daily/${dh.record_date}`}
                        className={`inline-flex flex-col items-center rounded-[var(--radius-sm)] px-2 py-1 transition-colors ${
                          dh.is_today
                            ? 'bg-accent-soft text-accent-hover'
                            : 'text-text-secondary hover:bg-surface-hover'
                        }`}
                      >
                        <span className="text-[10px] font-semibold uppercase">
                          {WEEKDAY_SHORT[dh.day_of_week]}
                        </span>
                        <span className="metric-value text-xs font-semibold">
                          {dh.record_date.slice(8)}
                        </span>
                      </Link>
                    </th>
                  ))}
                  <th className="text-text-muted min-w-[68px] pl-2 pb-2.5 text-right font-medium">
                    Week
                  </th>
                </tr>
              </thead>
              <tbody className="divide-border-subtle divide-y">
                {filteredRows.map((row) => (
                  <tr key={row.tracker_id}>
                    <td className="bg-surface sticky left-0 z-10 py-2.5 pr-3">
                      <div className="flex items-center gap-2">
                        <span
                          className="h-2.5 w-2.5 shrink-0 rounded-full"
                          style={{ backgroundColor: resolveColorHex(row.tracker_color_token) }}
                          aria-hidden="true"
                        />
                        <div className="min-w-0">
                          <Link
                            to={`/trackers/${row.tracker_id}`}
                            className="text-text-primary hover:text-accent-hover block truncate font-medium"
                          >
                            {row.tracker_name}
                            {row.is_archived ? ' (Archived)' : ''}
                          </Link>
                          <p className="text-text-muted truncate text-[10px]">
                            {row.workspace_name ?? 'Standalone'} ·{' '}
                            {row.tracking_mode === 'yes_no' ? 'Yes/No' : 'Manual'}
                          </p>
                        </div>
                      </div>
                    </td>
                    {row.cells.map((cell) => {
                      const vis = getCellVisual(cell);
                      const aria = `${row.tracker_name} ${cell.record_date}: ${cell.status_label}${cell.entry_count > 0 ? `, ${cell.entry_count} entries` : ''}`;
                      return (
                        <td key={cell.record_date} className="px-1 py-2">
                          <button
                            type="button"
                            aria-label={aria}
                            title={aria}
                            onClick={() =>
                              setActiveCell({
                                trackerId: row.tracker_id,
                                trackerName: row.tracker_name,
                                dateStr: cell.record_date,
                              })
                            }
                            className="flex h-11 w-full flex-col items-center justify-center rounded-[var(--radius-sm)] border transition-colors hover:border-accent"
                            style={{ backgroundColor: vis.bg, borderColor: vis.border }}
                          >
                            <CellIcon symbol={vis.symbol} />
                            <span className="metric-value text-text-secondary mt-0.5 text-[9px] leading-none">
                              {cell.entry_count > 0
                                ? (cell.aggregated_value ?? `${cell.entry_count}×`)
                                : cell.has_manual_mark
                                  ? 'Mark'
                                  : cell.is_exempt
                                    ? 'Rest'
                                    : ''}
                            </span>
                          </button>
                        </td>
                      );
                    })}
                    <td className="metric-value text-text-secondary py-2.5 pl-2 text-right text-[11px]">
                      {row.week_logged_days}/7
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Mobile Stacked Cards */}
          <div className="flex flex-col gap-3 sm:hidden">
            {filteredRows.map((row) => (
              <div
                key={row.tracker_id}
                className="bg-surface-elevated border-border-subtle flex flex-col gap-2.5 rounded-[var(--radius-md)] border p-3"
              >
                <div className="flex items-center justify-between gap-2">
                  <div className="flex min-w-0 items-center gap-2">
                    <span
                      className="h-2.5 w-2.5 shrink-0 rounded-full"
                      style={{ backgroundColor: resolveColorHex(row.tracker_color_token) }}
                      aria-hidden="true"
                    />
                    <Link
                      to={`/trackers/${row.tracker_id}`}
                      className="text-text-primary truncate text-sm font-medium"
                    >
                      {row.tracker_name}
                    </Link>
                  </div>
                  <span className="metric-value text-text-muted text-[11px]">
                    {row.week_logged_days}/7
                  </span>
                </div>
                <div className="grid grid-cols-7 gap-1">
                  {row.cells.map((cell, idx) => {
                    const vis = getCellVisual(cell);
                    const aria = `${row.tracker_name} ${cell.record_date}: ${cell.status_label}`;
                    return (
                      <button
                        key={cell.record_date}
                        type="button"
                        aria-label={aria}
                        onClick={() =>
                          setActiveCell({
                            trackerId: row.tracker_id,
                            trackerName: row.tracker_name,
                            dateStr: cell.record_date,
                          })
                        }
                        className="flex min-h-[44px] flex-col items-center justify-center gap-0.5 rounded-[var(--radius-sm)] border"
                        style={{ backgroundColor: vis.bg, borderColor: vis.border }}
                      >
                        <span className="text-text-muted text-[9px] font-semibold">
                          {WEEKDAY_SHORT[idx]?.slice(0, 1)}
                        </span>
                        <CellIcon symbol={vis.symbol} />
                      </button>
                    );
                  })}
                </div>
              </div>
            ))}
          </div>

          <div className="border-border-subtle text-text-muted mt-4 flex flex-wrap gap-3 border-t pt-3 text-[11px]">
            <span className="inline-flex items-center gap-1">
              <Check className="text-status-complete h-3 w-3" /> Achieved
            </span>
            <span className="inline-flex items-center gap-1">
              <Minus className="text-status-partial h-3 w-3" /> Partial / Mixed
            </span>
            <span className="inline-flex items-center gap-1">
              <X className="text-status-missed h-3 w-3" /> Missed
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="bg-status-unlogged border-border-default h-2.5 w-2.5 rounded-[2px] border" />
              Unlogged (Not Missed)
            </span>
          </div>
        </Card>
      )}

      {activeCell && (
        <WeeklyCellModal
          isOpen={true}
          trackerId={activeCell.trackerId}
          trackerName={activeCell.trackerName}
          dateStr={activeCell.dateStr}
          presets={presets}
          onClose={() => setActiveCell(null)}
          onChanged={() => void load()}
        />
      )}
    </div>
  );
}
