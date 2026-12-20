import { NavLink } from 'react-router';
import { PanelLeftClose, PanelLeftOpen } from 'lucide-react';
import { APP_ROUTES, NAV_GROUPS } from '../routes';

interface SidebarProps {
  collapsed: boolean;
  onToggleCollapse: () => void;
}

export function Sidebar({ collapsed, onToggleCollapse }: SidebarProps) {
  return (
    <aside
      aria-label="Primary navigation"
      className={`bg-surface border-border-default hidden shrink-0 flex-col border-r transition-[width] duration-200 ease-out md:flex ${
        collapsed ? 'w-[64px]' : 'w-[240px]'
      }`}
    >
      <div className="border-border-subtle flex h-[56px] items-center justify-between border-b px-3">
        <div className="flex min-w-0 items-center gap-2.5 overflow-hidden">
          <div className="bg-accent-soft border-accent/30 text-accent-hover flex h-8 w-8 shrink-0 items-center justify-center rounded-[var(--radius-sm)] border text-sm font-semibold">
            स
          </div>
          {!collapsed && (
            <div className="min-w-0">
              <p className="text-text-primary truncate text-sm font-semibold tracking-tight">
                SANKALPA
              </p>
              <p className="text-text-muted truncate text-[10px] tracking-wider uppercase">
                M1 Foundation
              </p>
            </div>
          )}
        </div>
        {!collapsed && (
          <button
            type="button"
            onClick={onToggleCollapse}
            aria-label="Collapse sidebar"
            title="Collapse sidebar ([)"
            className="text-text-muted hover:bg-surface-hover hover:text-text-primary flex h-7 w-7 shrink-0 items-center justify-center rounded-[var(--radius-sm)] transition-colors"
          >
            <PanelLeftClose className="h-4 w-4" aria-hidden="true" />
          </button>
        )}
      </div>

      {collapsed && (
        <div className="flex justify-center pt-2">
          <button
            type="button"
            onClick={onToggleCollapse}
            aria-label="Expand sidebar"
            title="Expand sidebar ([)"
            className="text-text-muted hover:bg-surface-hover hover:text-text-primary flex h-8 w-8 items-center justify-center rounded-[var(--radius-sm)] transition-colors"
          >
            <PanelLeftOpen className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>
      )}

      <nav className="flex flex-1 flex-col gap-5 overflow-y-auto px-2 py-4">
        {NAV_GROUPS.map((group) => {
          const items = APP_ROUTES.filter((r) => r.group === group);
          return (
            <div key={group} className="flex flex-col gap-1">
              {!collapsed && (
                <p className="text-text-muted px-2.5 pb-1 text-[11px] font-semibold tracking-wider uppercase">
                  {group}
                </p>
              )}
              {items.map((route) => {
                const Icon = route.icon;
                return (
                  <NavLink
                    key={route.path}
                    to={route.path}
                    end={route.path === '/'}
                    title={collapsed ? route.label : undefined}
                    className={({ isActive }) =>
                      `flex items-center gap-2.5 rounded-[var(--radius-sm)] px-2.5 py-2 text-sm font-medium transition-colors duration-150 ${
                        collapsed ? 'justify-center' : ''
                      } ${
                        isActive
                          ? 'bg-accent-soft text-text-primary'
                          : 'text-text-secondary hover:bg-surface-hover hover:text-text-primary'
                      }`
                    }
                  >
                    <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                    {!collapsed && <span className="truncate">{route.label}</span>}
                  </NavLink>
                );
              })}
            </div>
          );
        })}
      </nav>

      <div className="border-border-subtle border-t p-3">
        {collapsed ? (
          <div
            className="bg-surface-elevated border-border-default text-text-muted metric-value mx-auto flex h-8 w-8 items-center justify-center rounded-full border text-[10px]"
            title="Formula v1.0.0"
          >
            v1
          </div>
        ) : (
          <div className="bg-surface-elevated border-border-subtle flex items-center justify-between rounded-[var(--radius-sm)] border px-2.5 py-2">
            <div>
              <p className="text-text-primary text-xs font-medium">Formula v1.0.0</p>
              <p className="text-text-muted text-[11px]">Obsidian Dark</p>
            </div>
            <span className="bg-score-missing/25 text-text-secondary rounded-full px-2 py-0.5 text-[10px] font-medium">
              M1
            </span>
          </div>
        )}
      </div>
    </aside>
  );
}
