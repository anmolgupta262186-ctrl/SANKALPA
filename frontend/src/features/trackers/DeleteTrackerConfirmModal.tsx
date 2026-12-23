import { AlertTriangle } from 'lucide-react';
import { Button } from '../../components/ui/Button';
import { Modal } from '../../components/ui/Modal';
import type { TrackerRead } from '../../lib/platformTypes';

interface DeleteTrackerConfirmModalProps {
  isOpen: boolean;
  tracker: TrackerRead;
  deleting?: boolean;
  onClose: () => void;
  onArchiveInstead: () => void;
  onConfirmDelete: () => void;
}

export function DeleteTrackerConfirmModal({
  isOpen,
  tracker,
  deleting = false,
  onClose,
  onArchiveInstead,
  onConfirmDelete,
}: DeleteTrackerConfirmModalProps) {
  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Delete Tracker Permanently"
      maxWidthClass="max-w-md"
    >
      <div className="flex flex-col gap-4">
        <div className="bg-danger/10 border-danger/30 flex items-start gap-2.5 rounded-[var(--radius-sm)] border p-3 text-xs leading-relaxed">
          <AlertTriangle className="text-danger mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <div className="space-y-1">
            <p className="text-text-primary font-semibold">
              This will permanently delete &ldquo;{tracker.name}&rdquo;
            </p>
            <p className="text-text-secondary">
              All <span className="metric-value text-text-primary">{tracker.entry_count}</span>{' '}
              logged entries, field definitions, daily summaries, and per-tracker calendar marks
              will be removed. Any historical immutable score snapshots remain preserved.
            </p>
          </div>
        </div>

        <p className="text-text-muted text-xs">
          Tip: <strong className="text-text-secondary">Archive</strong> is the recommended
          reversible option — it hides this tracker while keeping all historical data intact.
        </p>

        <div className="flex flex-wrap justify-end gap-2">
          <Button variant="secondary" size="sm" onClick={onArchiveInstead} disabled={deleting}>
            Archive Instead
          </Button>
          <Button variant="ghost" size="sm" onClick={onClose} disabled={deleting}>
            Cancel
          </Button>
          <Button variant="danger" size="sm" isLoading={deleting} onClick={onConfirmDelete}>
            Delete Permanently
          </Button>
        </div>
      </div>
    </Modal>
  );
}
