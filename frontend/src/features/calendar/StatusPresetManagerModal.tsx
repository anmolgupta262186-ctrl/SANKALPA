import { useState, type FormEvent } from 'react';
import { Archive } from 'lucide-react';
import { Button } from '../../components/ui/Button';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Input } from '../../components/ui/Input';
import { Modal } from '../../components/ui/Modal';
import { Select } from '../../components/ui/Select';
import { apiClient } from '../../lib/apiClient';
import { extractErrorMessage } from '../../lib/errors';
import {
  resolveColorHex,
  type PresetStatusKind,
  type StatusPresetRead,
} from '../../lib/platformTypes';

interface StatusPresetManagerModalProps {
  isOpen: boolean;
  presets: StatusPresetRead[];
  onClose: () => void;
  onChanged: () => void;
}

export function StatusPresetManagerModal({
  isOpen,
  presets,
  onClose,
  onChanged,
}: StatusPresetManagerModalProps) {
  const [label, setLabel] = useState('');
  const [statusKey, setStatusKey] = useState('');
  const [statusKind, setStatusKind] = useState<PresetStatusKind>('complete');
  const [colorHex, setColorHex] = useState('#38bdf8');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<{ message: string; requestId: string | null } | null>(null);

  const handleCreate = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const cleanedLabel = label.trim();
    const cleanedKey = (statusKey || cleanedLabel)
      .trim()
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, '_')
      .replace(/^_+|_+$/g, '')
      .slice(0, 40);
    if (!cleanedLabel || !cleanedKey) {
      setError({ message: 'Label and status key are required.', requestId: null });
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await apiClient.createStatusPreset({
        status_key: cleanedKey,
        label: cleanedLabel,
        status_kind: statusKind,
        color_token: colorHex,
        sort_order: presets.length,
      });
      setLabel('');
      setStatusKey('');
      onChanged();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleArchive = async (preset: StatusPresetRead) => {
    setBusy(true);
    setError(null);
    try {
      await apiClient.archiveStatusPreset(preset.id);
      onChanged();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Manage Status Presets" maxWidthClass="max-w-lg">
      <div className="flex flex-col gap-4">
        {error && (
          <ErrorBanner title="Preset error" message={error.message} requestId={error.requestId} />
        )}

        <form onSubmit={(e) => void handleCreate(e)} className="grid grid-cols-2 gap-2.5">
          <Input
            label="Label"
            value={label}
            onChange={(e) => setLabel(e.target.value)}
            placeholder="e.g. Deep Flow Day"
            required
          />
          <Input
            label="Key (optional)"
            className="font-mono"
            value={statusKey}
            onChange={(e) => setStatusKey(e.target.value)}
            placeholder="deep_flow"
          />
          <Select
            label="Semantic kind"
            value={statusKind}
            onChange={(e) => setStatusKind(e.target.value as PresetStatusKind)}
          >
            <option value="complete">Complete / On Track</option>
            <option value="partial">Partial</option>
            <option value="missed">Missed</option>
            <option value="neutral">Neutral / Rest</option>
          </Select>
          <Input
            label="Color (#RRGGBB)"
            className="font-mono"
            value={colorHex}
            onChange={(e) => setColorHex(e.target.value)}
            placeholder="#38bdf8"
          />
          <div className="col-span-2 flex justify-end">
            <Button type="submit" variant="primary" size="sm" isLoading={busy}>
              Add Preset
            </Button>
          </div>
        </form>

        <div className="border-border-subtle max-h-60 overflow-y-auto rounded-[var(--radius-sm)] border">
          <ul className="divide-border-subtle divide-y">
            {presets.map((p) => (
              <li key={p.id} className="flex items-center justify-between gap-2 px-3 py-2 text-xs">
                <div className="flex items-center gap-2">
                  <span
                    className="h-3 w-3 rounded-full"
                    style={{ backgroundColor: resolveColorHex(p.color_token) }}
                    aria-hidden="true"
                  />
                  <span className="text-text-primary font-medium">{p.label}</span>
                  <span className="text-text-muted">({p.status_kind})</span>
                </div>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => void handleArchive(p)}
                  aria-label={`Archive ${p.label}`}
                  disabled={busy}
                >
                  <Archive className="h-3.5 w-3.5" aria-hidden="true" />
                </Button>
              </li>
            ))}
          </ul>
        </div>
        <p className="text-text-muted text-[11px]">
          Up to 20 active presets. Archiving a preset preserves label & color snapshots on past
          marked dates.
        </p>
      </div>
    </Modal>
  );
}
