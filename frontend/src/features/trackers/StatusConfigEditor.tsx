import { useState } from 'react';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { Input } from '../../components/ui/Input';
import { ALLOWED_COLOR_TOKENS, type StatusConfigEntry } from '../../lib/platformTypes';

interface StatusConfigEditorProps {
  value: Record<string, unknown>;
  onSave: (next: Record<string, unknown>) => void;
  saving?: boolean;
}

const BUCKETS = ['complete', 'partial', 'missed', 'neutral', 'unlogged'] as const;

export function StatusConfigEditor({ value, onSave, saving = false }: StatusConfigEditorProps) {
  const [draft, setDraft] = useState<Record<string, StatusConfigEntry>>(() => {
    const out: Record<string, StatusConfigEntry> = {};
    for (const bucket of BUCKETS) {
      const existing = value[bucket] as Partial<StatusConfigEntry> | undefined;
      out[bucket] = {
        label: existing?.label ?? bucket.charAt(0).toUpperCase() + bucket.slice(1),
        status_kind: existing?.status_kind ?? bucket,
        color_token:
          existing?.color_token ??
          (bucket === 'complete'
            ? 'emerald'
            : bucket === 'partial'
              ? 'amber'
              : bucket === 'missed'
                ? 'rose'
                : bucket === 'neutral'
                  ? 'slate'
                  : '#1F2631'),
      };
    }
    return out;
  });

  return (
    <Card className="flex flex-col gap-4 p-4">
      <div>
        <h3 className="text-text-primary text-sm font-semibold">Custom Status Labels & Colors</h3>
        <p className="text-text-muted text-[11px]">
          Historical calendar summaries keep snapshots of the label active when logged (ARD-14).
        </p>
      </div>

      <div className="flex flex-col gap-2.5">
        {BUCKETS.map((bucket) => (
          <div
            key={bucket}
            className="bg-surface-elevated border-border-subtle grid grid-cols-1 items-end gap-2.5 rounded-[var(--radius-sm)] border p-3 sm:grid-cols-3"
          >
            <div>
              <p className="text-text-muted text-[11px] uppercase">{bucket}</p>
              <Input
                label="Display label"
                value={draft[bucket].label}
                onChange={(e) =>
                  setDraft((prev) => ({
                    ...prev,
                    [bucket]: { ...prev[bucket], label: e.target.value },
                  }))
                }
              />
            </div>
            <Input
              label="Color token or #RRGGBB"
              className="font-mono"
              value={draft[bucket].color_token}
              onChange={(e) =>
                setDraft((prev) => ({
                  ...prev,
                  [bucket]: { ...prev[bucket], color_token: e.target.value },
                }))
              }
            />
            <div className="flex flex-wrap gap-1.5">
              {ALLOWED_COLOR_TOKENS.slice(0, 5).map((c) => (
                <button
                  key={c.key}
                  type="button"
                  title={c.label}
                  onClick={() =>
                    setDraft((prev) => ({
                      ...prev,
                      [bucket]: { ...prev[bucket], color_token: c.hex },
                    }))
                  }
                  className="h-6 w-6 rounded-full border border-white/20"
                  style={{ backgroundColor: c.hex }}
                />
              ))}
            </div>
          </div>
        ))}
      </div>

      <div className="flex justify-end">
        <Button variant="primary" size="sm" isLoading={saving} onClick={() => onSave(draft)}>
          Save Status Config
        </Button>
      </div>
    </Card>
  );
}
