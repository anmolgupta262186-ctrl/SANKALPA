import { useEffect, useState } from 'react';
import { Outlet, useLocation } from 'react-router';
import { CommandPalette } from '../../components/CommandPalette';
import type { ConnectionState } from '../../components/SyncStatusBadge';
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
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [moreOpen, setMoreOpen] = useState(false);

  const meta = getRouteMeta(location.pathname);
  const pageTitle = meta?.label ?? 'SANKALPA';

  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault();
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

      if (!isTyping && event.key === '[') {
        event.preventDefault();
        setSidebarCollapsed((prev) => !prev);
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, []);

  return (
    <div className="bg-canvas text-text-primary flex min-h-screen w-full">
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

        <main className="mx-auto w-full max-w-[1280px] flex-1 px-4 pt-5 pb-24 md:px-6 md:pb-8">
          <Outlet />
        </main>
      </div>

      <MobileBottomNav
        onOpenCommandPalette={() => setPaletteOpen(true)}
        onOpenMore={() => setMoreOpen(true)}
      />
      <MoreDrawer isOpen={moreOpen} onClose={() => setMoreOpen(false)} />
      <CommandPalette isOpen={paletteOpen} onClose={() => setPaletteOpen(false)} />
    </div>
  );
}
