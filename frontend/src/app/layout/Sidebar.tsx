import { NavLink } from 'react-router';
import { Folder, FolderPlus, PanelLeftClose, PanelLeftOpen, Plus } from 'lucide-react';
import { usePlatform } from '../providers/PlatformProvider';
import { resolveColorHex } from '../../lib/platformTypes';
import { APP_ROUTES } from '../routes';

interface SidebarProps {
  collapsed: boolean;
  onToggleCollapse: () => void;
}

export function Sidebar({ collapsed, onToggleCollapse }: SidebarProps) {
  const { workspaces, openAddTracker, openCreateWorkspace } = usePlatform();
  const coreRoutes = APP_ROUTES.filter((r) => r.group === 'Core System');
  const systemRoutes = APP_ROUTES.filter((r) => r.group === 'System');

  const renderRoute = (route: (typeof APP_ROUTES)[number]) => {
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
  };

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
                Platform Core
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

      {/* Distinct Quick Actions */}
      <div className="border-border-subtle flex flex-col gap-1.5 border-b p-2">
        <button
          type="button"
          onClick={openAddTracker}
          title="Add Tracker"
          aria-label="Add Tracker"
          className={`bg-accent hover:bg-accent-hover flex items-center gap-2 rounded-[var(--radius-sm)] px-2.5 py-1.5 text-xs font-medium text-white transition-colors ${
            collapsed ? 'justify-center' : ''
          }`}
        >
          <Plus className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          {!collapsed && <span className="truncate">Add Tracker</span>}
        </button>
        <button
          type="button"
          onClick={openCreateWorkspace}
          title="Create Workspace"
          aria-label="Create Workspace"
          className={`bg-surface-elevated border-border-default text-text-secondary hover:bg-surface-hover hover:text-text-primary flex items-center gap-2 rounded-[var(--radius-sm)] border px-2.5 py-1.5 text-xs font-medium transition-colors ${
            collapsed ? 'justify-center' : ''
          }`}
        >
          <FolderPlus className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          {!collapsed && <span className="truncate">Create Workspace</span>}
        </button>
      </div>

      <nav className="flex flex-1 flex-col gap-5 overflow-y-auto px-2 py-4">
        <div className="flex flex-col gap-1">
          {!collapsed && (
            <p className="text-text-muted px-2.5 pb-1 text-[11px] font-semibold tracking-wider uppercase">
              Core System
            </p>
          )}
          {coreRoutes.map(renderRoute)}
        </div>

        <div className="flex flex-col gap-1">
          {!collapsed && (
            <div className="flex items-center justify-between px-2.5 pb-1">
              <p className="text-text-muted text-[11px] font-semibold tracking-wider uppercase">
                My Workspaces
              </p>
              <button
                type="button"
                onClick={openCreateWorkspace}
                aria-label="New workspace"
                className="text-text-muted hover:text-text-primary"
              >
                <Plus className="h-3 w-3" aria-hidden="true" />
              </button>
            </div>
          )}
          {workspaces.length === 0
            ? !collapsed && (
                <p className="text-text-muted px-2.5 py-1 text-[11px]">No workspaces yet</p>
              )
            : workspaces.map((ws) => (
                <NavLink
                  key={ws.id}
                  to={`/w/${ws.slug}`}
                  title={collapsed ? ws.name : undefined}
                  className={({ isActive }) =>
                    `flex items-center gap-2.5 rounded-[var(--radius-sm)] px-2.5 py-1.5 text-sm font-medium transition-colors duration-150 ${
                      collapsed ? 'justify-center' : ''
                    } ${
                      isActive
                        ? 'bg-accent-soft text-text-primary'
                        : 'text-text-secondary hover:bg-surface-hover hover:text-text-primary'
                    }`
                  }
                >
                  <Folder
                    className="h-4 w-4 shrink-0"
                    style={{ color: resolveColorHex(ws.color_token) }}
                    aria-hidden="true"
                  />
                  {!collapsed && <span className="flex-1 truncate">{ws.name}</span>}
                  {!collapsed && ws.tracker_count > 0 && (
                    <span className="metric-value text-text-muted text-[10px]">
                      {ws.tracker_count}
                    </span>
                  )}
                </NavLink>
              ))}
        </div>

        <div className="flex flex-col gap-1">
          {!collapsed && (
            <p className="text-text-muted px-2.5 pb-1 text-[11px] font-semibold tracking-wider uppercase">
              System
            </p>
          )}
          {systemRoutes.map(renderRoute)}
        </div>
      </nav>

      <div className="border-border-subtle border-t p-3">
        {collapsed ? (
          <div
            className="bg-surface-elevated border-border-default text-text-muted metric-value mx-auto flex h-8 w-8 items-center justify-center rounded-full border text-[10px]"
            title="Obsidian Dark · v1.0.0"
          >
            v1.0
          </div>
        ) : (
          <div className="bg-surface-elevated border-border-subtle flex items-center justify-between rounded-[var(--radius-sm)] border px-2.5 py-2">
            <div>
              <p className="text-text-primary text-xs font-medium">Obsidian Dark</p>
              <p className="text-text-muted text-[11px]">Local-first SQLite</p>
            </div>
            <span className="bg-accent-soft text-accent-hover rounded-full px-2 py-0.5 text-[10px] font-medium">
              v1.0.0
            </span>
          </div>
        )}
      </div>
    </aside>
  );
}
