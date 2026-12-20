import { LogOut, Search } from 'lucide-react';
import { SyncStatusBadge, type ConnectionState } from '../../components/SyncStatusBadge';

interface TopBarProps {
  title: string;
  userDisplayName?: string;
  connectionStatus: ConnectionState;
  onOpenCommandPalette: () => void;
  onLogout?: () => void;
}

export function TopBar({
  title,
  userDisplayName,
  connectionStatus,
  onOpenCommandPalette,
  onLogout,
}: TopBarProps) {
  return (
    <header className="bg-canvas/90 border-border-subtle sticky top-0 z-20 flex h-[56px] items-center justify-between gap-3 border-b px-4 backdrop-blur-sm md:px-6">
      <div className="flex min-w-0 items-center gap-2.5">
        <div className="bg-accent-soft border-accent/30 text-accent-hover flex h-7 w-7 shrink-0 items-center justify-center rounded-[var(--radius-sm)] border text-xs font-semibold md:hidden">
          स
        </div>
        <h1 className="text-text-primary truncate text-[16px] font-semibold tracking-tight md:text-[18px]">
          {title}
        </h1>
      </div>

      <div className="flex shrink-0 items-center gap-2">
        <button
          type="button"
          onClick={onOpenCommandPalette}
          aria-label="Open command palette"
          className="bg-surface border-border-default text-text-secondary hover:bg-surface-hover hover:text-text-primary flex h-9 items-center gap-2 rounded-[var(--radius-sm)] border px-2.5 text-xs font-medium transition-colors"
        >
          <Search className="h-3.5 w-3.5" aria-hidden="true" />
          <span className="hidden sm:inline">Search</span>
          <kbd className="bg-surface-elevated border-border-subtle text-text-muted hidden rounded border px-1.5 py-0.5 font-mono text-[10px] sm:inline">
            Ctrl K
          </kbd>
        </button>

        <SyncStatusBadge status={connectionStatus} />

        {userDisplayName && (
          <span className="text-text-secondary hidden max-w-[140px] truncate text-xs font-medium lg:inline">
            {userDisplayName}
          </span>
        )}

        {onLogout && (
          <button
            type="button"
            onClick={onLogout}
            aria-label="Sign out"
            title="Sign out"
            className="text-text-secondary hover:bg-surface-hover hover:text-text-primary flex h-9 w-9 items-center justify-center rounded-[var(--radius-sm)] transition-colors"
          >
            <LogOut className="h-4 w-4" aria-hidden="true" />
          </button>
        )}
      </div>
    </header>
  );
}
