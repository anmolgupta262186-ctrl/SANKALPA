import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router';
import { ExternalLink, Plus, StickyNote, X } from 'lucide-react';
import { usePlatform } from '../../app/providers/PlatformProvider';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Skeleton } from '../../components/ui/Skeleton';
import { apiClient } from '../../lib/apiClient';
import { extractErrorMessage } from '../../lib/errors';
import { formatTimeShort } from '../../lib/format';
import {
  resolveColorHex,
  type DayInspectorSummariesRead,
  type DayMarkRead,
  type StatusPresetRead,
  type TrackerRead,
} from '../../lib/platformTypes';
import { QuickLogEntryModal } from '../trackers/QuickLogEntryModal';

interface SelectedDayDetailPanelProps {
  dateStr: string;
  selectedTrackerId: string;
  presets: StatusPresetRead[];
  existingTrackerMark?: DayMarkRead | null;
  onClose?: () => void;
  onChanged: () => void;
}

export function SelectedDayDetailPanel({
  dateStr,
  selectedTrackerId,
  presets,
  existingTrackerMark = null,
  onClose,
  onChanged,
}: SelectedDayDetailPanelProps) {
  const { standardTrackers, userTimezone } = usePlatform();
  const [data, setData] = useState<DayInspectorSummariesRead | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<{ message: string; requestId: string | null } | null>(null);
  const [quickLogTracker, setQuickLogTracker] = useState<TrackerRead | null>(null);

  const activeMark: DayMarkRead | null = selectedTrackerId
    ? existingTrackerMark
    : (data?.overall_mark ?? null);

  const [presetDraft, setPresetDraft] = useState<{ key: string; presetId: string; notes: string }>({
    key: '',
    presetId: '',
    notes: '',
  });
  const draftKey = `${dateStr}:${selectedTrackerId}:${activeMark?.id ?? 'none'}:${activeMark?.version ?? 0}`;
  const presetId =
    presetDraft.key === draftKey
      ? presetDraft.presetId
      : (activeMark?.preset_id ?? presets[0]?.id ?? '');
  const notes = presetDraft.key === draftKey ? presetDraft.notes : (activeMark?.notes ?? '');

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiClient.getDaySummaries(dateStr, true);
      setData(res);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [dateStr]);

  useEffect(() => {
    let active = true;
    const run = async () => {
      try {
        const res = await apiClient.getDaySummaries(dateStr, true);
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
  }, [dateStr]);

  const handleSaveMark = async () => {
    if (!presetId) return;
    setSaving(true);
    setError(null);
    try {
      const payload = { preset_id: presetId, notes: notes.trim() || null };
      if (selectedTrackerId) {
        await apiClient.upsertTrackerMark(selectedTrackerId, dateStr, payload);
      } else {
        await apiClient.upsertOverallMark(dateStr, payload);
      }
      await load();
      onChanged();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleClearMark = async () => {
    setSaving(true);
    setError(null);
    try {
      if (selectedTrackerId) {
        await apiClient.deleteTrackerMark(selectedTrackerId, dateStr);
      } else {
        await apiClient.deleteOverallMark(dateStr);
      }
      await load();
      onChanged();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const toggleFlag = async (
    key: 'is_rest_day' | 'is_sick_or_travel_day' | 'zero_spend_confirmed',
  ) => {
    if (!data) return;
    setSaving(true);
    setError(null);
    try {
      await apiClient.updateDayFlags(dateStr, {
        is_rest_day:
          key === 'is_rest_day' ? !data.flags?.is_rest_day : Boolean(data.flags?.is_rest_day),
        is_sick_or_travel_day:
          key === 'is_sick_or_travel_day'
            ? !data.flags?.is_sick_or_travel_day
            : Boolean(data.flags?.is_sick_or_travel_day),
        zero_spend_confirmed:
          key === 'zero_spend_confirmed'
            ? !data.flags?.zero_spend_confirmed
            : Boolean(data.flags?.zero_spend_confirmed),
      });
      await load();
      onChanged();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const visibleSummaries = data
    ? selectedTrackerId
      ? data.summaries.filter((s) => s.tracker_id === selectedTrackerId)
      : data.summaries
    : [];

  return (
    <Card
      className="flex flex-col gap-4 p-4"
      aria-label={`Daily detail for ${dateStr}`}
      role="region"
    >
      <div className="flex items-start justify-between gap-2">
        <div>
          <h3 className="metric-value text-text-primary text-sm font-semibold">{dateStr}</h3>
          <p className="text-text-muted text-[11px]">
            {selectedTrackerId ? 'Per-tracker day details' : 'Overall day details (excl. private)'}
          </p>
        </div>
        <div className="flex items-center gap-1.5">
          <Link
            to={`/daily/${dateStr}`}
            className="text-accent-hover hover:text-text-primary inline-flex items-center gap-1 text-[11px] font-medium"
          >
            Inspect
            <ExternalLink className="h-3 w-3" aria-hidden="true" />
          </Link>
          {onClose && (
            <Button variant="ghost" size="sm" aria-label="Close day detail" onClick={onClose}>
              <X className="h-3.5 w-3.5" aria-hidden="true" />
            </Button>
          )}
        </div>
      </div>

      {error && (
        <ErrorBanner
          title="Could not update day"
          message={error.message}
          requestId={error.requestId}
        />
      )}

      {/* Manual Mark Editor */}
      <div className="border-border-subtle flex flex-col gap-2.5 border-t pt-3">
        <p className="text-text-secondary text-xs font-medium">
          {selectedTrackerId ? 'Manual Tracker Status' : 'Manual Overall Status'}
        </p>
        <div className="flex flex-wrap gap-1.5">
          {presets.map((p) => {
            const active = presetId === p.id;
            const hex = resolveColorHex(p.color_token);
            return (
              <button
                key={p.id}
                type="button"
                onClick={() => setPresetDraft({ key: draftKey, presetId: p.id, notes })}
                className={`inline-flex items-center gap-1.5 rounded-[var(--radius-sm)] border px-2.5 py-1 text-[11px] font-medium transition-colors ${
                  active
                    ? 'border-accent bg-accent-soft text-text-primary'
                    : 'border-border-default bg-surface text-text-secondary hover:bg-surface-hover'
                }`}
              >
                <span
                  className="h-2 w-2 rounded-full"
                  style={{ backgroundColor: hex }}
                  aria-hidden="true"
                />
                {p.label}
              </button>
            );
          })}
        </div>
        <div className="flex flex-col gap-1">
          <label
            htmlFor={`detail-notes-${dateStr}`}
            className="text-text-secondary text-[11px] font-medium"
          >
            Notes (optional)
          </label>
          <textarea
            id={`detail-notes-${dateStr}`}
            rows={2}
            maxLength={4000}
            value={notes}
            onChange={(e) => setPresetDraft({ key: draftKey, presetId, notes: e.target.value })}
            placeholder="Optional context for this day..."
            className="bg-surface border-border-default text-text-primary placeholder:text-text-muted focus:border-accent-hover rounded-[var(--radius-sm)] border px-2.5 py-1.5 text-xs"
          />
        </div>
        <div className="flex flex-wrap items-center justify-between gap-2">
          {activeMark ? (
            <Button
              type="button"
              variant="ghost"
              size="sm"
              disabled={saving}
              onClick={() => void handleClearMark()}
            >
              Clear Mark
            </Button>
          ) : (
            <span />
          )}
          <Button
            type="button"
            variant="primary"
            size="sm"
            isLoading={saving}
            disabled={!presetId}
            onClick={() => void handleSaveMark()}
          >
            Save Mark
          </Button>
        </div>
      </div>

      {/* Day Context Flags */}
      {!selectedTrackerId && data && (
        <div className="border-border-subtle flex flex-col gap-2 border-t pt-3">
          <p className="text-text-secondary text-xs font-medium">Day Context Flags</p>
          <div className="flex flex-wrap gap-1.5">
            <Button
              variant={data.flags?.is_rest_day ? 'primary' : 'secondary'}
              size="sm"
              disabled={saving}
              onClick={() => void toggleFlag('is_rest_day')}
            >
              Rest Day
            </Button>
            <Button
              variant={data.flags?.is_sick_or_travel_day ? 'primary' : 'secondary'}
              size="sm"
              disabled={saving}
              onClick={() => void toggleFlag('is_sick_or_travel_day')}
            >
              Sick / Travel
            </Button>
            <Button
              variant={data.flags?.zero_spend_confirmed ? 'primary' : 'secondary'}
              size="sm"
              disabled={saving}
              onClick={() => void toggleFlag('zero_spend_confirmed')}
            >
              Zero Spend
            </Button>
          </div>
        </div>
      )}

      {/* Tracker Summaries & Entries */}
      <div className="border-border-subtle flex flex-col gap-2.5 border-t pt-3">
        <div className="flex items-center justify-between gap-2">
          <p className="text-text-secondary text-xs font-medium">Logged Activity</p>
          {selectedTrackerId && (
            <Button
              variant="secondary"
              size="sm"
              onClick={() => {
                const found = standardTrackers.find((t) => t.id === selectedTrackerId);
                if (found) setQuickLogTracker(found);
              }}
            >
              <Plus className="h-3 w-3" aria-hidden="true" />
              Log
            </Button>
          )}
        </div>

        {loading ? (
          <Skeleton className="h-20 w-full" />
        ) : visibleSummaries.length === 0 ? (
          <p className="text-text-muted text-xs">
            No logged entries for this date (unlogged is not treated as failure).
          </p>
        ) : (
          <ul className="space-y-2.5">
            {visibleSummaries.map((s) => {
              const matchedTracker = standardTrackers.find((t) => t.id === s.tracker_id);
              return (
                <li
                  key={s.id}
                  className="bg-surface-elevated border-border-subtle rounded-[var(--radius-sm)] border p-2.5 text-xs"
                >
                  <div className="flex items-center justify-between gap-2">
                    <Link
                      to={`/trackers/${s.tracker_id}`}
                      className="text-text-primary hover:text-accent-hover truncate font-medium"
                    >
                      {s.tracker_name ?? 'Tracker'}
                    </Link>
                    <div className="flex shrink-0 items-center gap-1.5">
                      <Badge
                        tone={
                          s.status_kind === 'complete'
                            ? 'elite'
                            : s.status_kind === 'partial'
                              ? 'steady'
                              : s.status_kind === 'missed'
                                ? 'drift'
                                : 'neutral'
                        }
                      >
                        {s.status_label_snapshot}
                      </Badge>
                    </div>
                  </div>
                  <div className="text-text-muted mt-1 flex flex-wrap items-center justify-between gap-2 text-[11px]">
                    <span className="metric-value">
                      {s.entry_count} {s.entry_count === 1 ? 'entry' : 'entries'}
                      {s.aggregated_value !== null ? ` · ${s.aggregated_value}` : ''}
                      {s.computed_rating ? ` · ${s.computed_rating}/${s.rating_scale_max}` : ''}
                    </span>
                    {matchedTracker && (
                      <button
                        type="button"
                        onClick={() => setQuickLogTracker(matchedTracker)}
                        className="text-accent-hover hover:text-text-primary font-medium"
                      >
                        + Add
                      </button>
                    )}
                  </div>
                  {s.entries && s.entries.length > 0 && (
                    <ul className="border-border-subtle mt-2 space-y-1 border-t pt-1.5">
                      {s.entries.map((entry) => (
                        <li
                          key={entry.id}
                          className="text-text-secondary flex items-start justify-between gap-2 text-[11px]"
                        >
                          <span className="metric-value text-text-muted shrink-0">
                            {formatTimeShort(entry.occurred_at_utc, userTimezone)}
                          </span>
                          <span className="text-text-primary flex-1 truncate">
                            {entry.primary_numeric_value !== null
                              ? entry.primary_numeric_value
                              : entry.primary_boolean_value !== null
                                ? entry.primary_boolean_value
                                  ? 'Achieved'
                                  : 'Not Achieved'
                                : entry.computed_status_key}
                            {entry.notes && (
                              <span className="text-text-muted ml-1 inline-flex items-center gap-0.5">
                                <StickyNote className="inline h-2.5 w-2.5" aria-hidden="true" />
                                {entry.notes}
                              </span>
                            )}
                          </span>
                        </li>
                      ))}
                    </ul>
                  )}
                </li>
              );
            })}
          </ul>
        )}
      </div>

      {quickLogTracker && (
        <QuickLogEntryModal
          isOpen={true}
          tracker={quickLogTracker}
          defaultDate={dateStr}
          onClose={() => setQuickLogTracker(null)}
          onSaved={() => {
            setQuickLogTracker(null);
            void load();
            onChanged();
          }}
        />
      )}
    </Card>
  );
}
