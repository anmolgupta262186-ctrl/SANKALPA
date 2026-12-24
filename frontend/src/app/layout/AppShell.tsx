import { useEffect, useRef, useState } from 'react';
import { Outlet, useLocation, useNavigate } from 'react-router';
import { WifiOff } from 'lucide-react';
import { CommandPalette } from '../../components/CommandPalette';
import type { ConnectionState } from '../../components/SyncStatusBadge';
import { AddTrackerModal } from '../../features/trackers/AddTrackerModal';
import { WorkspaceFormModal } from '../../features/workspaces/WorkspaceFormModal';
import { PlatformProvider } from '../providers/PlatformProvider';
import { getRouteMeta } from '../routes';
import { MobileBottomNav } from './MobileBottomNav';
import { MoreDrawer } from './MoreDrawer';
import { Sidebar } from './Sidebar';
import { TopBar } from './TopBar';

interface AppShellProps {
  userDisplayName?: string;
  connectionStatus?: ConnectionState;
  onLogout?: () => void;
}

export function AppShell({
  userDisplayName,
  connectionStatus = 'online',
  onLogout,
}: AppShellProps) {
  const location = useLocation();
  const navigate = useNavigate();
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [moreOpen, setMoreOpen] = useState(false);
  const [addTrackerOpen, setAddTrackerOpen] = useState(false);
  const [createWorkspaceOpen, setCreateWorkspaceOpen] = useState(false);
  const [refreshToken, setRefreshToken] = useState(0);
  const gChordTimerRef = useRef<number | null>(null);
  const gChordPendingRef = useRef(false);

  const meta = getRouteMeta(location.pathname);
  const pageTitle = location.pathname.startsWith('/w/') ? 'Workspace' : (meta?.label ?? 'SANKALPA');

  useEffect(() => {
    const clearChord = () => {
      gChordPendingRef.current = false;
      if (gChordTimerRef.current !== null) {
        window.clearTimeout(gChordTimerRef.current);
        gChordTimerRef.current = null;
      }
    };

    const handleKeyDown = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault();
        clearChord();
        setPaletteOpen((prev) => !prev);
        return;
      }

      const target = event.target as HTMLElement | null;
      const isTyping =
        target !== null &&
        (target.tagName === 'INPUT' ||
          target.tagName === 'TEXTAREA' ||
          target.tagName === 'SELECT' ||
          target.isContentEditable);

      if (isTyping || event.metaKey || event.ctrlKey || event.altKey) {
        clearChord();
        return;
      }

      const anyDialogOpen = document.querySelector('[role="dialog"][aria-modal="true"]') !== null;
      if (anyDialogOpen) {
        clearChord();
        return;
      }

      if (event.key === '[') {
        event.preventDefault();
        clearChord();
        setSidebarCollapsed((prev) => !prev);
        return;
      }

      const key = event.key.toLowerCase();
      if (gChordPendingRef.current) {
        clearChord();
        const routeMap: Record<string, string> = {
          d: '/',
          c: '/calendar',
          t: '/trackers',
          s: '/scoring',
          a: '/analytics',
        };
        const dest = routeMap[key];
        if (dest) {
          event.preventDefault();
          navigate(dest);
        }
        return;
      }

      if (key === 'g') {
        gChordPendingRef.current = true;
        gChordTimerRef.current = window.setTimeout(() => {
          clearChord();
        }, 1000);
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => {
      clearChord();
      window.removeEventListener('keydown', handleKeyDown);
    };
  }, [navigate]);

  return (
    <PlatformProvider
      refreshToken={refreshToken}
      onOpenAddTracker={() => setAddTrackerOpen(true)}
      onOpenCreateWorkspace={() => setCreateWorkspaceOpen(true)}
    >
      <div className="bg-canvas text-text-primary flex min-h-screen w-full">
        <a
          href="#main-content"
          className="bg-accent focus:text-white sr-only rounded-[var(--radius-sm)] px-3 py-2 text-xs font-medium focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:shadow-lg"
        >
          Skip to main content
        </a>
        <Sidebar
          collapsed={sidebarCollapsed}
          onToggleCollapse={() => setSidebarCollapsed((prev) => !prev)}
        />

        <div className="flex min-w-0 flex-1 flex-col">
          <TopBar
            title={pageTitle}
            userDisplayName={userDisplayName}
            connectionStatus={connectionStatus}
            onOpenCommandPalette={() => setPaletteOpen(true)}
            onLogout={onLogout}
          />

          {connectionStatus === 'offline' && (
            <div
              role="status"
              aria-live="polite"
              className="bg-warning/12 border-warning/30 text-warning flex items-center gap-2 border-b px-4 py-2 text-xs font-medium md:px-6"
            >
              <WifiOff className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              <span>
                Offline — Read-Only Mode. Viewing previously cached data. Creating, editing, or
                deleting entries requires the local SANKALPA server.
              </span>
            </div>
          )}

          <main
            id="main-content"
            tabIndex={-1}
            className="mx-auto w-full max-w-[1280px] flex-1 px-4 pt-5 pb-24 focus:outline-none md:px-6 md:pb-8"
          >
            <Outlet />
          </main>
        </div>

        <MobileBottomNav
          onOpenCommandPalette={() => setPaletteOpen(true)}
          onOpenMore={() => setMoreOpen(true)}
        />
        <MoreDrawer isOpen={moreOpen} onClose={() => setMoreOpen(false)} />
        <CommandPalette isOpen={paletteOpen} onClose={() => setPaletteOpen(false)} />

        <AddTrackerModal
          isOpen={addTrackerOpen}
          onClose={() => setAddTrackerOpen(false)}
          onCreated={(tracker) => {
            setAddTrackerOpen(false);
            setRefreshToken((n) => n + 1);
            navigate(`/trackers/${tracker.id}`);
          }}
        />
        <WorkspaceFormModal
          isOpen={createWorkspaceOpen}
          onClose={() => setCreateWorkspaceOpen(false)}
          onSaved={(workspace) => {
            setCreateWorkspaceOpen(false);
            setRefreshToken((n) => n + 1);
            navigate(`/w/${workspace.slug}`);
          }}
        />
      </div>
    </PlatformProvider>
  );
}
