export type ConnectionState = 'checking' | 'online' | 'offline';

interface SyncStatusBadgeProps {
  status: ConnectionState;
}

const STATUS_META: Record<ConnectionState, { label: string; dotClass: string }> = {
  checking: { label: 'Checking...', dotClass: 'bg-text-muted' },
  online: { label: 'Online', dotClass: 'bg-success' },
  offline: { label: 'Offline (Read-Only)', dotClass: 'bg-warning' },
};

export function SyncStatusBadge({ status }: SyncStatusBadgeProps) {
  const meta = STATUS_META[status];
  return (
    <span
      className="bg-surface-elevated border-border-default text-text-secondary inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-medium whitespace-nowrap"
      aria-live="polite"
    >
      <span className={`h-1.5 w-1.5 shrink-0 rounded-full ${meta.dotClass}`} aria-hidden="true" />
      <span className={status === 'offline' ? 'inline' : 'hidden sm:inline'}>{meta.label}</span>
    </span>
  );
}
