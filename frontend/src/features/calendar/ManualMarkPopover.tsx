import { useState } from 'react';
import { Trash2 } from 'lucide-react';
import { Button } from '../../components/ui/Button';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Input } from '../../components/ui/Input';
import { Modal } from '../../components/ui/Modal';
import { resolveColorHex, type DayMarkRead, type StatusPresetRead } from '../../lib/platformTypes';

interface ManualMarkPopoverProps {
  isOpen: boolean;
  dateStr: string;
  presets: StatusPresetRead[];
  existingMark: DayMarkRead | null;
  saving?: boolean;
  error?: { message: string; requestId: string | null } | null;
  onClose: () => void;
  onSave: (payload: { preset_id: string; notes: string | null }) => void;
  onClear: () => void;
}

function ManualMarkPopoverBody({
  presets,
  existingMark,
  saving = false,
  error = null,
  onClose,
  onSave,
  onClear,
}: Omit<ManualMarkPopoverProps, 'isOpen' | 'dateStr'>) {
  const [selectedPresetId, setSelectedPresetId] = useState(
    () => existingMark?.preset_id ?? presets[0]?.id ?? '',
  );
  const [notes, setNotes] = useState(() => existingMark?.notes ?? '');

  return (
    <div className="flex flex-col gap-4">
      {error && (
        <ErrorBanner
          title="Could not save mark"
          message={error.message}
          requestId={error.requestId}
        />
      )}

      <div className="grid grid-cols-2 gap-2">
        {presets.map((preset) => {
          const hex = resolveColorHex(preset.color_token);
          const active = selectedPresetId === preset.id;
          return (
            <button
              key={preset.id}
              type="button"
              onClick={() => setSelectedPresetId(preset.id)}
              className={`flex items-center gap-2 rounded-[var(--radius-sm)] border px-3 py-2 text-left text-xs font-medium transition-colors ${
                active
                  ? 'bg-surface-hover border-accent text-text-primary'
                  : 'bg-surface border-border-subtle text-text-secondary hover:bg-surface-hover'
              }`}
            >
              <span
                className="h-3 w-3 shrink-0 rounded-full"
                style={{ backgroundColor: hex }}
                aria-hidden="true"
              />
              <span className="truncate">{preset.label}</span>
            </button>
          );
        })}
      </div>

      <Input
        label="Notes (optional)"
        value={notes}
        onChange={(e) => setNotes(e.target.value)}
        placeholder="Why was today marked this way?"
      />

      <div className="flex items-center justify-between gap-2 pt-1">
        {existingMark ? (
          <Button variant="ghost" size="sm" onClick={onClear} disabled={saving}>
            <Trash2 className="text-danger h-3.5 w-3.5" aria-hidden="true" />
            Clear mark
          </Button>
        ) : (
          <span />
        )}
        <div className="flex gap-2">
          <Button variant="secondary" size="sm" onClick={onClose} disabled={saving}>
            Cancel
          </Button>
          <Button
            variant="primary"
            size="sm"
            isLoading={saving}
            disabled={!selectedPresetId}
            onClick={() =>
              onSave({
                preset_id: selectedPresetId,
                notes: notes.trim() || null,
              })
            }
          >
            Save Mark
          </Button>
        </div>
      </div>
    </div>
  );
}

export function ManualMarkPopover({
  isOpen,
  dateStr,
  presets,
  existingMark,
  saving = false,
  error = null,
  onClose,
  onSave,
  onClear,
}: ManualMarkPopoverProps) {
  return (
    <Modal isOpen={isOpen} onClose={onClose} title={`Mark ${dateStr}`} maxWidthClass="max-w-md">
      {isOpen && (
        <ManualMarkPopoverBody
          key={`${dateStr}-${existingMark?.id ?? 'new'}-${presets.length}`}
          presets={presets}
          existingMark={existingMark}
          saving={saving}
          error={error}
          onClose={onClose}
          onSave={onSave}
          onClear={onClear}
        />
      )}
    </Modal>
  );
}
