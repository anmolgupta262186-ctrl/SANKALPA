import { useState } from 'react';
import { Edit2, Trash2 } from 'lucide-react';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Modal } from '../../components/ui/Modal';
import { apiClient } from '../../lib/apiClient';
import { extractErrorMessage } from '../../lib/errors';
import type { TrackerEntryRead, TrackerRead } from '../../lib/platformTypes';
import { TrackerEntryForm } from './TrackerEntryForm';

interface TrackerEntriesListProps {
  tracker: TrackerRead;
  entries: TrackerEntryRead[];
  onChanged: () => void;
}

export function TrackerEntriesList({ tracker, entries, onChanged }: TrackerEntriesListProps) {
  const [editing, setEditing] = useState<TrackerEntryRead | null>(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<{ message: string; requestId: string | null } | null>(null);

  const handleUpdate = async (payload: {
    record_date: string;
    values_json: Record<string, unknown>;
    notes: string | null;
  }) => {
    if (!editing) return;
    setSaving(true);
    setError(null);
    try {
      await apiClient.updateEntry(editing.id, {
        version: editing.version,
        record_date: payload.record_date,
        values_json: payload.values_json,
        notes: payload.notes,
      });
      setEditing(null);
      onChanged();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (entryId: string) => {
    try {
      await apiClient.deleteEntry(entryId);
      onChanged();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  if (entries.length === 0) {
    return (
      <p className="text-text-muted py-6 text-center text-xs">
        No entries logged yet. Use &ldquo;Log Entry&rdquo; to record your first entry.
      </p>
    );
  }

  return (
    <div className="flex flex-col gap-2">
      {entries.map((entry) => {
        const snap = entry.target_snapshot_json;
        const isYesNo = tracker.tracking_mode === 'yes_no';
        const visiblePairs = Object.entries(entry.values_json).filter(
          ([k]) => !['achieved', 'evaluation_source', 'observed_value'].includes(k),
        );
        return (
          <div
            key={entry.id}
            className="bg-surface-elevated border-border-subtle flex flex-wrap items-start justify-between gap-3 rounded-[var(--radius-sm)] border px-3.5 py-2.5"
          >
            <div className="min-w-0 flex-1 space-y-1">
              <div className="flex flex-wrap items-center gap-2">
                <span className="metric-value text-text-primary text-xs font-semibold">
                  {entry.record_date}
                </span>
                <span className="metric-value text-text-muted text-[11px]">
                  {entry.occurred_at_utc.slice(11, 16)} UTC
                </span>
                {isYesNo && (
                  <Badge tone={entry.primary_boolean_value ? 'elite' : 'drift'}>
                    {entry.primary_boolean_value ? 'Achieved' : 'Not Achieved'}
                  </Badge>
                )}
                {isYesNo && entry.values_json.observed_value !== undefined && (
                  <span className="metric-value text-text-secondary text-[11px]">
                    Observed: {String(entry.values_json.observed_value)}{' '}
                    {snap?.unit ? String(snap.unit) : ''}
                  </span>
                )}
                {isYesNo && snap?.kind === 'threshold_condition' && (
                  <span className="text-text-muted text-[10px]">
                    (frozen: {String(snap.operator)} {String(snap.target_value)}{' '}
                    {String(snap.unit ?? '')})
                  </span>
                )}
              </div>

              {visiblePairs.length > 0 && (
                <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs">
                  {visiblePairs.map(([key, val]) => {
                    const field = tracker.fields.find((f) => f.field_key === key);
                    const formatted = Array.isArray(val)
                      ? val.length > 0 && typeof val[0] === 'object'
                        ? `${val.filter((i) => (i as { done?: boolean }).done).length}/${val.length}`
                        : val.join(', ')
                      : String(val ?? '—');
                    return (
                      <span key={key} className="text-text-secondary">
                        <span className="text-text-muted">{field?.label ?? key}:</span>{' '}
                        <span className="metric-value text-text-primary">{formatted}</span>
                        {field?.unit ? ` ${field.unit}` : ''}
                      </span>
                    );
                  })}
                </div>
              )}

              {entry.notes && <p className="text-text-muted text-[11px]">{entry.notes}</p>}
            </div>

            <div className="flex shrink-0 items-center gap-1">
              <Button
                variant="ghost"
                size="sm"
                onClick={() => {
                  setError(null);
                  setEditing(entry);
                }}
                aria-label={`Edit entry ${entry.record_date}`}
              >
                <Edit2 className="h-3.5 w-3.5" aria-hidden="true" />
              </Button>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => void handleDelete(entry.id)}
                aria-label={`Delete entry ${entry.record_date}`}
              >
                <Trash2 className="text-danger h-3.5 w-3.5" aria-hidden="true" />
              </Button>
            </div>
          </div>
        );
      })}

      <Modal
        isOpen={Boolean(editing)}
        onClose={() => setEditing(null)}
        title="Edit Entry"
        maxWidthClass="max-w-md"
      >
        {editing && (
          <TrackerEntryForm
            tracker={tracker}
            defaultDate={editing.record_date}
            initialValues={editing.values_json}
            initialNotes={editing.notes}
            submitLabel="Update Entry"
            submitting={saving}
            error={error}
            onSubmit={(p) => void handleUpdate(p)}
            onCancel={() => setEditing(null)}
          />
        )}
      </Modal>
    </div>
  );
}
