import { NavLink } from 'react-router';
import { X } from 'lucide-react';
import { APP_ROUTES } from '../routes';

interface MoreDrawerProps {
  isOpen: boolean;
  onClose: () => void;
}

export function MoreDrawer({ isOpen, onClose }: MoreDrawerProps) {
  if (!isOpen) return null;

  const secondary = APP_ROUTES.filter((r) => !r.mobilePrimary);

  return (
    <div
      className="fixed inset-0 z-40 flex items-end bg-black/70 backdrop-blur-[2px] md:hidden"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-label="More navigation routes"
        className="bg-surface-elevated border-border-default w-full rounded-t-[var(--radius-lg)] border-t p-4 pb-[max(1rem,env(safe-area-inset-bottom))]"
      >
        <div className="border-border-subtle mb-3 flex items-center justify-between border-b pb-3">
          <h2 className="text-text-primary text-sm font-semibold">All Modules</h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close drawer"
            className="text-text-secondary hover:bg-surface-hover flex h-9 w-9 items-center justify-center rounded-[var(--radius-sm)]"
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>
        <div className="grid grid-cols-2 gap-2">
          {secondary.map((route) => {
            const Icon = route.icon;
            return (
              <NavLink
                key={route.path}
                to={route.path}
                onClick={onClose}
                className={({ isActive }) =>
                  `flex min-h-[44px] items-center gap-2.5 rounded-[var(--radius-sm)] border px-3 py-2 text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-accent-soft border-accent/30 text-text-primary'
                      : 'bg-surface border-border-subtle text-text-secondary hover:bg-surface-hover hover:text-text-primary'
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                <span className="truncate">{route.label}</span>
              </NavLink>
            );
          })}
        </div>
      </div>
    </div>
  );
}
