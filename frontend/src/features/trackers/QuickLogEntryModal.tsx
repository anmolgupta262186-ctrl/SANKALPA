import { useState } from 'react';
import { Modal } from '../../components/ui/Modal';
import { apiClient } from '../../lib/apiClient';
import { extractErrorMessage } from '../../lib/errors';
import type { TrackerEntryRead, TrackerRead } from '../../lib/platformTypes';
import { TrackerEntryForm } from './TrackerEntryForm';

interface QuickLogEntryModalProps {
  isOpen: boolean;
  tracker: TrackerRead;
  defaultDate: string;
  onClose: () => void;
  onSaved: (entry: TrackerEntryRead) => void;
}

export function QuickLogEntryModal({
  isOpen,
  tracker,
  defaultDate,
  onClose,
  onSaved,
}: QuickLogEntryModalProps) {
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<{ message: string; requestId: string | null } | null>(null);

  const handleSubmit = async (payload: {
    record_date: string;
    values_json: Record<string, unknown>;
    notes: string | null;
  }) => {
    setSubmitting(true);
    setError(null);
    try {
      const saved = await apiClient.createEntry(tracker.id, {
        record_date: payload.record_date,
        values_json: payload.values_json,
        notes: payload.notes,
        source: 'manual',
      });
      onSaved(saved);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title={`Log ${tracker.name}`} maxWidthClass="max-w-md">
      <TrackerEntryForm
        tracker={tracker}
        defaultDate={defaultDate}
        submitLabel="Save Entry"
        submitting={submitting}
        error={error}
        onSubmit={(p) => void handleSubmit(p)}
        onCancel={onClose}
      />
    </Modal>
  );
}
