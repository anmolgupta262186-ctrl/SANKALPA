import { ShieldAlert } from 'lucide-react';
import { Card } from '../../components/ui/Card';
import { Input } from '../../components/ui/Input';

export interface PrivacyDraft {
  hide_private_mode: boolean;
  vault_autolock_seconds: number;
  vault_include_restraint_signal: boolean;
}

interface PrivacySectionProps {
  draft: PrivacyDraft;
  onChange: (next: PrivacyDraft) => void;
}

export function PrivacySection({ draft, onChange }: PrivacySectionProps) {
  return (
    <Card className="flex flex-col gap-4">
      <div>
        <h2 className="text-text-primary text-[15px] font-semibold">Privacy & Storage Posture</h2>
        <p className="text-text-muted mt-0.5 text-xs">
          Separates ordinary Private Trackers (session auth & UI exclusion, ARD-11) from the gated
          encrypted Private Vault (ARD-07).
        </p>
      </div>

      <div className="bg-score-steady/10 border-score-steady/30 flex items-start gap-2.5 rounded-[var(--radius-sm)] border p-3 text-xs leading-relaxed">
        <ShieldAlert className="text-score-steady mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
        <p className="text-text-secondary">
          <strong className="text-text-primary">Host disk notice (R-06):</strong> The current Ubuntu
          root partition uses unencrypted ext4. Backend data directories apply owner-only POSIX
          permissions (0700/0600), which provide OS access control only —{' '}
          <strong className="text-text-primary">not encryption at rest</strong>. Ordinary Private
          Trackers use session auth, <span className="font-mono">hide_private_mode</span>, and
          backend authorization — they are not encrypted. The separate Private Vault remains gated
          pending independent <span className="font-mono">gocryptfs</span> evaluation.
        </p>
      </div>

      <div className="flex flex-col gap-3">
        <label className="bg-surface-elevated border-border-subtle flex cursor-pointer items-start justify-between gap-4 rounded-[var(--radius-sm)] border p-3">
          <div>
            <p className="text-text-primary text-sm font-medium">Hide Private Mode</p>
            <p className="text-text-muted text-xs">
              Hides the Private tab in Tracker Studio (and future Vault navigation) from view.
            </p>
          </div>
          <input
            type="checkbox"
            checked={draft.hide_private_mode}
            onChange={(e) => onChange({ ...draft, hide_private_mode: e.target.checked })}
            className="accent-accent mt-1 h-4 w-4 shrink-0"
          />
        </label>

        <label className="bg-surface-elevated border-border-subtle flex cursor-pointer items-start justify-between gap-4 rounded-[var(--radius-sm)] border p-3">
          <div>
            <p className="text-text-primary text-sm font-medium">
              Include anonymized restraint signal (opt-in, gated Vault)
            </p>
            <p className="text-text-muted text-xs">
              OFF by default (OD-07 / SC-03). Never exposes labels or counts to dashboards or logs.
            </p>
          </div>
          <input
            type="checkbox"
            checked={draft.vault_include_restraint_signal}
            onChange={(e) =>
              onChange({ ...draft, vault_include_restraint_signal: e.target.checked })
            }
            className="accent-accent mt-1 h-4 w-4 shrink-0"
          />
        </label>

        <div className="max-w-xs pt-1">
          <Input
            label="Vault auto-lock timeout (seconds)"
            type="number"
            min={30}
            max={3600}
            className="metric-value"
            value={draft.vault_autolock_seconds}
            onChange={(e) => onChange({ ...draft, vault_autolock_seconds: Number(e.target.value) })}
            hint="Allowed range: 30 – 3600 seconds (default 300s)"
          />
        </div>
      </div>
    </Card>
  );
}
