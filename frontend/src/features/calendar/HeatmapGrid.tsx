import { useMemo, useRef, useState } from 'react';
import { resolveColorHex, type CalendarHeatmapDay } from '../../lib/platformTypes';

interface HeatmapGridProps {
  days: CalendarHeatmapDay[];
  weekStartDay?: number; // 0=Sun, 1=Mon..6=Sat
  today?: string;
  selectedDate?: string | null;
  onSelectDate?: (dateStr: string) => void;
  compact?: boolean;
  showLegend?: boolean;
  ariaLabel?: string;
}

const MONTH_NAMES = [
  'Jan',
  'Feb',
  'Mar',
  'Apr',
  'May',
  'Jun',
  'Jul',
  'Aug',
  'Sep',
  'Oct',
  'Nov',
  'Dec',
];
const DAY_LETTERS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];

function parseUtcWeekday(dateStr: string): number {
  const parts = dateStr.split('-').map(Number);
  return new Date(Date.UTC(parts[0] ?? 2026, (parts[1] ?? 1) - 1, parts[2] ?? 1)).getUTCDay();
}

function getCellStyle(day: CalendarHeatmapDay): { backgroundColor: string; borderColor: string } {
  if (day.status_kind === 'unlogged') {
    return { backgroundColor: '#1F2631', borderColor: '#252D3A' };
  }
  if (day.status_source === 'manual_mark') {
    const hex = resolveColorHex(day.status_color_token);
    return { backgroundColor: hex, borderColor: hex };
  }
  if (day.status_kind === 'neutral') {
    return { backgroundColor: '#475569', borderColor: '#64748b' };
  }
  if (day.status_kind === 'missed') {
    return { backgroundColor: '#f43f5e', borderColor: '#fb7185' };
  }
  if (day.status_kind === 'partial') {
    return { backgroundColor: '#f59e0b', borderColor: '#fbbf24' };
  }
  // complete (honest intensity shading: level 3 = emerald-600, level 4 = emerald-400/500)
  if (day.intensity >= 4) {
    return { backgroundColor: '#10b981', borderColor: '#34d399' };
  }
  return { backgroundColor: '#059669', borderColor: '#10b981' };
}

function formatTooltip(day: CalendarHeatmapDay): string {
  const parts: string[] = [day.record_date, day.status_label];
  if (day.status_source === 'manual_mark') {
    parts.push('(manual mark)');
  } else if (day.status_source === 'exemption') {
    parts.push('(exempt)');
  }
  if (day.entry_count > 0) {
    parts.push(`${day.entry_count} ${day.entry_count === 1 ? 'entry' : 'entries'}`);
  }
  if (day.scheduled_tracker_count > 0 && !day.computed_rating) {
    parts.push(`${day.logged_tracker_count}/${day.scheduled_tracker_count} logged`);
  }
  if (day.computed_rating && day.rating_scale_max) {
    parts.push(`rating ${day.computed_rating}/${day.rating_scale_max}`);
  }
  if (day.is_rest_day) parts.push('Rest');
  if (day.is_sick_or_travel_day) parts.push('Sick/Travel');
  if (day.has_notes) parts.push('Has note');
  return parts.join(' · ');
}

export function HeatmapLegend() {
  return (
    <div
      className="text-text-muted flex flex-wrap items-center gap-x-3 gap-y-1.5 text-[11px]"
      aria-label="Heatmap legend"
    >
      <span className="inline-flex items-center gap-1.5">
        <span
          className="h-2.5 w-2.5 rounded-[2px] border"
          style={{ backgroundColor: '#1F2631', borderColor: '#252D3A' }}
          aria-hidden="true"
        />
        Unlogged (Not Missed)
      </span>
      <span className="inline-flex items-center gap-1.5">
        <span
          className="h-2.5 w-2.5 rounded-[2px] border"
          style={{ backgroundColor: '#475569', borderColor: '#64748b' }}
          aria-hidden="true"
        />
        Rest / Exempt
      </span>
      <span className="inline-flex items-center gap-1.5">
        <span
          className="h-2.5 w-2.5 rounded-[2px] border"
          style={{ backgroundColor: '#f43f5e', borderColor: '#fb7185' }}
          aria-hidden="true"
        />
        Missed
      </span>
      <span className="inline-flex items-center gap-1.5">
        <span
          className="h-2.5 w-2.5 rounded-[2px] border"
          style={{ backgroundColor: '#f59e0b', borderColor: '#fbbf24' }}
          aria-hidden="true"
        />
        Partial / Mixed
      </span>
      <span className="inline-flex items-center gap-1.5">
        <span
          className="h-2.5 w-2.5 rounded-[2px] border"
          style={{ backgroundColor: '#059669', borderColor: '#10b981' }}
          aria-hidden="true"
        />
        <span
          className="h-2.5 w-2.5 rounded-[2px] border"
          style={{ backgroundColor: '#10b981', borderColor: '#34d399' }}
          aria-hidden="true"
        />
        Achieved
      </span>
      <span className="inline-flex items-center gap-1.5">
        <span
          className="h-2.5 w-2.5 rounded-[2px] border ring-1 ring-white/50"
          style={{ backgroundColor: '#6366f1', borderColor: '#818cf8' }}
          aria-hidden="true"
        />
        Manual Mark
      </span>
    </div>
  );
}

export function HeatmapGrid({
  days,
  weekStartDay = 1,
  today,
  selectedDate,
  onSelectDate,
  compact = false,
  showLegend = true,
  ariaLabel = 'Activity heatmap',
}: HeatmapGridProps) {
  const [hoveredDay, setHoveredDay] = useState<CalendarHeatmapDay | null>(null);
  const cellRefs = useRef<Map<string, HTMLButtonElement>>(new Map());

  const { columns, monthMarkers, weekdayLabels, dateToIndex } = useMemo(() => {
    const startOffset =
      days.length > 0 ? (parseUtcWeekday(days[0]!.record_date) - weekStartDay + 7) % 7 : 0;

    const slots: Array<CalendarHeatmapDay | null> = [];
    for (let i = 0; i < startOffset; i += 1) {
      slots.push(null);
    }
    for (const d of days) {
      slots.push(d);
    }
    while (slots.length % 7 !== 0) {
      slots.push(null);
    }

    const cols: Array<Array<CalendarHeatmapDay | null>> = [];
    for (let i = 0; i < slots.length; i += 7) {
      cols.push(slots.slice(i, i + 7));
    }

    const markers: Array<{ colIndex: number; label: string }> = [];
    let lastMonth = -1;
    cols.forEach((col, colIdx) => {
      const firstReal = col.find((c): c is CalendarHeatmapDay => c !== null);
      if (!firstReal) return;
      const monthNum = Number(firstReal.record_date.slice(5, 7));
      if (monthNum !== lastMonth) {
        markers.push({ colIndex: colIdx, label: MONTH_NAMES[monthNum - 1] ?? '' });
        lastMonth = monthNum;
      }
    });

    const labels = Array.from({ length: 7 }, (_, row) => {
      const dayIdx = (weekStartDay + row) % 7;
      return DAY_LETTERS[dayIdx] ?? '';
    });

    const idxMap = new Map<string, number>();
    days.forEach((d, idx) => idxMap.set(d.record_date, idx));

    return { columns: cols, monthMarkers: markers, weekdayLabels: labels, dateToIndex: idxMap };
  }, [days, weekStartDay]);

  const activeDay = useMemo(() => {
    if (hoveredDay) return hoveredDay;
    if (selectedDate) {
      return days.find((d) => d.record_date === selectedDate) ?? null;
    }
    return null;
  }, [hoveredDay, selectedDate, days]);

  const handleKeyDown = (event: React.KeyboardEvent<HTMLButtonElement>, dateStr: string) => {
    const idx = dateToIndex.get(dateStr);
    if (idx === undefined) return;
    let delta = 0;
    if (event.key === 'ArrowRight') delta = 7;
    else if (event.key === 'ArrowLeft') delta = -7;
    else if (event.key === 'ArrowDown') delta = 1;
    else if (event.key === 'ArrowUp') delta = -1;
    if (delta === 0) return;
    event.preventDefault();
    const target = days[idx + delta];
    if (target) {
      cellRefs.current.get(target.record_date)?.focus();
      setHoveredDay(target);
    }
  };

  const cellSizeClass = compact ? 'h-2.5 w-2.5 sm:h-3 sm:w-3' : 'h-3 w-3';
  const cellStepPx = compact ? 14 : 15;
  const markerMap = new Map<number, string>();
  for (const m of monthMarkers) {
    markerMap.set(m.colIndex, m.label);
  }

  return (
    <div className="flex flex-col gap-3">
      <div className="overflow-x-auto pb-1">
        <div
          className="inline-flex flex-col gap-1"
          role="grid"
          aria-label={ariaLabel}
          onMouseLeave={() => setHoveredDay(null)}
        >
          {/* Month labels */}
          <div className="flex items-end pl-8" aria-hidden="true">
            {columns.map((_, colIdx) => {
              const label = markerMap.get(colIdx);
              return (
                <div
                  key={`m-${colIdx}`}
                  className="text-text-muted shrink-0 overflow-visible text-[10px] leading-none whitespace-nowrap"
                  style={{ width: `${cellStepPx}px` }}
                >
                  {label ?? ''}
                </div>
              );
            })}
          </div>

          <div className="flex gap-1.5">
            {/* Weekday labels */}
            <div className="flex w-6 shrink-0 flex-col gap-[3px]" aria-hidden="true">
              {weekdayLabels.map((lbl, rowIdx) => (
                <div
                  key={`wd-${rowIdx}`}
                  className={`${cellSizeClass} text-text-muted flex items-center text-[9px] leading-none`}
                >
                  {rowIdx === 0 || rowIdx === 2 || rowIdx === 4 ? lbl : ''}
                </div>
              ))}
            </div>

            {/* Week columns */}
            <div className="flex gap-[3px]">
              {columns.map((col, colIdx) => (
                <div key={`col-${colIdx}`} className="flex flex-col gap-[3px]" role="row">
                  {col.map((cell, rowIdx) => {
                    if (!cell) {
                      return (
                        <div
                          key={`empty-${colIdx}-${rowIdx}`}
                          className={`${cellSizeClass} shrink-0`}
                          aria-hidden="true"
                        />
                      );
                    }
                    const style = getCellStyle(cell);
                    const isToday = today === cell.record_date;
                    const isSelected = selectedDate === cell.record_date;
                    const tip = formatTooltip(cell);
                    const ringClass = isSelected
                      ? 'ring-2 ring-text-primary'
                      : isToday
                        ? 'ring-2 ring-accent-hover'
                        : cell.status_source === 'manual_mark'
                          ? 'ring-1 ring-white/45'
                          : '';
                    return (
                      <button
                        key={cell.record_date}
                        ref={(el) => {
                          if (el) cellRefs.current.set(cell.record_date, el);
                          else cellRefs.current.delete(cell.record_date);
                        }}
                        type="button"
                        role="gridcell"
                        aria-label={tip}
                        aria-selected={isSelected}
                        title={tip}
                        onMouseEnter={() => setHoveredDay(cell)}
                        onFocus={() => setHoveredDay(cell)}
                        onKeyDown={(e) => handleKeyDown(e, cell.record_date)}
                        onClick={() => onSelectDate?.(cell.record_date)}
                        className={`${cellSizeClass} ${ringClass} shrink-0 rounded-[2px] border transition-transform focus:z-10 focus:scale-125 focus:outline-none ${onSelectDate ? 'cursor-pointer hover:scale-125' : 'cursor-default'}`}
                        style={style}
                      />
                    );
                  })}
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Hover / Focus status readout */}
      <div
        role="status"
        aria-live="polite"
        className="text-text-secondary bg-surface-elevated border-border-subtle flex min-h-[30px] flex-wrap items-center justify-between gap-2 rounded-[var(--radius-sm)] border px-2.5 py-1 text-[11px]"
      >
        {activeDay ? (
          <span className="metric-value truncate">{formatTooltip(activeDay)}</span>
        ) : (
          <span className="text-text-muted">
            Hover or focus any day for details. Click a date to inspect or mark it.
          </span>
        )}
      </div>

      {showLegend && <HeatmapLegend />}
    </div>
  );
}
