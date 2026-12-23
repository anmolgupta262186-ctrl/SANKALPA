import { NavLink } from 'react-router';
import { Calendar, FolderKanban, Home, MoreHorizontal, Plus } from 'lucide-react';

interface MobileBottomNavProps {
  onOpenCommandPalette: () => void;
  onOpenMore: () => void;
}

export function MobileBottomNav({ onOpenCommandPalette, onOpenMore }: MobileBottomNavProps) {
  const tabClass = ({ isActive }: { isActive: boolean }) =>
    `flex min-h-[44px] flex-1 flex-col items-center justify-center gap-0.5 text-[10px] font-medium transition-colors ${
      isActive ? 'text-accent-hover' : 'text-text-muted'
    }`;

  return (
    <nav
      aria-label="Mobile navigation"
      className="bg-surface/95 border-border-default fixed right-0 bottom-0 left-0 z-30 flex items-center justify-around border-t px-1 pt-1 pb-[max(0.25rem,env(safe-area-inset-bottom))] backdrop-blur-md md:hidden"
    >
      <NavLink to="/" end className={tabClass}>
        <Home className="h-5 w-5" aria-hidden="true" />
        <span>Home</span>
      </NavLink>
      <NavLink to="/calendar" className={tabClass}>
        <Calendar className="h-5 w-5" aria-hidden="true" />
        <span>Calendar</span>
      </NavLink>
      <button
        type="button"
        onClick={onOpenCommandPalette}
        aria-label="Quick navigation"
        className="bg-accent hover:bg-accent-hover mx-1 flex h-11 w-11 shrink-0 items-center justify-center rounded-full text-white shadow-lg transition-colors"
      >
        <Plus className="h-5 w-5" aria-hidden="true" />
      </button>
      <NavLink to="/trackers" className={tabClass}>
        <FolderKanban className="h-5 w-5" aria-hidden="true" />
        <span>Workspaces</span>
      </NavLink>
      <button
        type="button"
        onClick={onOpenMore}
        aria-label="More pages"
        className="text-text-muted flex min-h-[44px] flex-1 flex-col items-center justify-center gap-0.5 text-[10px] font-medium"
      >
        <MoreHorizontal className="h-5 w-5" aria-hidden="true" />
        <span>More</span>
      </button>
    </nav>
  );
}
