import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router';
import { ExternalLink, Plus } from 'lucide-react';
import { usePlatform } from '../../app/providers/PlatformProvider';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Modal } from '../../components/ui/Modal';
import { Skeleton } from '../../components/ui/Skeleton';
import { apiClient } from '../../lib/apiClient';
import { extractErrorMessage } from '../../lib/errors';
import { formatTimeShort } from '../../lib/format';
import {
  resolveColorHex,
  type StatusPresetRead,
  type TrackerEntryRead,
  type TrackerRead,
} from '../../lib/platformTypes';
import { TrackerEntryForm } from '../trackers/TrackerEntryForm';

interface WeeklyCellModalProps {
  isOpen: boolean;
  trackerId: string;
  trackerName: string;
  dateStr: string;
  presets: StatusPresetRead[];
  onClose: () => void;
  onChanged: () => void;
}

export function WeeklyCellModal({
  isOpen,
  trackerId,
  trackerName,
  dateStr,
  presets,
  onClose,
  onChanged,
}: WeeklyCellModalProps) {
  const { userTimezone } = usePlatform();
  const [tracker, setTracker] = useState<TrackerRead | null>(null);
  const [entries, setEntries] = useState<TrackerEntryRead[]>([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<{ message: string; requestId: string | null } | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [trk, ent] = await Promise.all([
        apiClient.getTracker(trackerId),
        apiClient.listEntries(trackerId, { from: dateStr, to: dateStr, limit: 50 }),
      ]);
      setTracker(trk);
      setEntries(ent.items);
      setShowForm(ent.items.length === 0);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [trackerId, dateStr]);

  useEffect(() => {
    if (!isOpen) return;
    let active = true;
    const run = async () => {
      try {
        const [trk, ent] = await Promise.all([
          apiClient.getTracker(trackerId),
          apiClient.listEntries(trackerId, { from: dateStr, to: dateStr, limit: 50 }),
        ]);
        if (!active) return;
        setTracker(trk);
        setEntries(ent.items);
        setShowForm(ent.items.length === 0);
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
  }, [isOpen, trackerId, dateStr]);

  const handleCreateEntry = async (payload: {
    record_date: string;
    values_json: Record<string, unknown>;
    notes: string | null;
  }) => {
    setBusy(true);
    setError(null);
    try {
      await apiClient.createEntry(trackerId, {
        record_date: payload.record_date,
        values_json: payload.values_json,
        notes: payload.notes,
        source: 'manual',
      });
      setShowForm(false);
      await load();
      onChanged();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleQuickMark = async (presetId: string) => {
    setBusy(true);
    setError(null);
    try {
      await apiClient.upsertTrackerMark(trackerId, dateStr, { preset_id: presetId, notes: null });
      onChanged();
      onClose();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={`${trackerName} — ${dateStr}`}
      maxWidthClass="max-w-lg"
    >
      <div className="flex flex-col gap-4">
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
          <div className="flex items-center gap-3">
            <Link
              to={`/trackers/${trackerId}`}
              className="text-accent-hover hover:text-text-primary inline-flex items-center gap-1 font-medium"
            >
              Open Tracker
              <ExternalLink className="h-3 w-3" aria-hidden="true" />
            </Link>
            <Link
              to={`/daily/${dateStr}`}
              className="text-text-secondary hover:text-text-primary inline-flex items-center gap-1 font-medium"
            >
              Inspect Day
              <ExternalLink className="h-3 w-3" aria-hidden="true" />
            </Link>
          </div>
          {!showForm && tracker && !tracker.is_archived && (
            <Button variant="secondary" size="sm" onClick={() => setShowForm(true)}>
              <Plus className="h-3 w-3" aria-hidden="true" />
              Log Entry
            </Button>
          )}
        </div>

        {error && (
          <ErrorBanner
            title="Could not load tracker day"
            message={error.message}
            requestId={error.requestId}
          />
        )}

        {loading ? (
          <Skeleton className="h-32 w-full" />
        ) : (
          <>
            {entries.length > 0 && (
              <div className="flex flex-col gap-2">
                <p className="text-text-secondary text-xs font-medium">
                  Existing Entries ({entries.length})
                </p>
                <ul className="border-border-subtle divide-border-subtle divide-y rounded-[var(--radius-sm)] border">
                  {entries.map((entry) => (
                    <li
                      key={entry.id}
                      className="flex items-center justify-between gap-2 px-3 py-2 text-xs"
                    >
                      <div className="min-w-0">
                        <p className="text-text-primary font-medium">
                          {entry.primary_numeric_value !== null
                            ? entry.primary_numeric_value
                            : entry.primary_boolean_value !== null
                              ? entry.primary_boolean_value
                                ? 'Achieved'
                                : 'Not Achieved'
                              : entry.computed_status_key}
                        </p>
                        {entry.notes && (
                          <p className="text-text-muted truncate text-[11px]">{entry.notes}</p>
                        )}
                      </div>
                      <span className="metric-value text-text-muted shrink-0 text-[11px]">
                        {formatTimeShort(entry.occurred_at_utc, userTimezone)}
                      </span>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {showForm && tracker && !tracker.is_archived && (
              <div className="border-border-subtle border-t pt-3">
                <TrackerEntryForm
                  tracker={tracker}
                  defaultDate={dateStr}
                  submitLabel="Save Entry"
                  submitting={busy}
                  error={null}
                  onSubmit={(p) => void handleCreateEntry(p)}
                  onCancel={entries.length > 0 ? () => setShowForm(false) : onClose}
                />
              </div>
            )}

            {presets.length > 0 && (
              <div className="border-border-subtle flex flex-col gap-2 border-t pt-3">
                <p className="text-text-secondary text-xs font-medium">
                  Quick Manual Status Override
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {presets.map((p) => (
                    <button
                      key={p.id}
                      type="button"
                      disabled={busy}
                      onClick={() => void handleQuickMark(p.id)}
                      className="border-border-default bg-surface hover:bg-surface-hover text-text-secondary hover:text-text-primary inline-flex items-center gap-1.5 rounded-[var(--radius-sm)] border px-2.5 py-1 text-[11px] font-medium transition-colors"
                    >
                      <span
                        className="h-2 w-2 rounded-full"
                        style={{ backgroundColor: resolveColorHex(p.color_token) }}
                        aria-hidden="true"
                      />
                      {p.label}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {tracker?.is_archived && (
              <Badge tone="neutral">Archived tracker — history is read-only.</Badge>
            )}
          </>
        )}
      </div>
    </Modal>
  );
}
