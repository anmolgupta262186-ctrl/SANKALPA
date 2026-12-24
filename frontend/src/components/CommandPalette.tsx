import { useEffect, useMemo, useRef, useState } from 'react';
import { useNavigate } from 'react-router';
import {
  Activity,
  Calendar,
  CalendarDays,
  CalendarRange,
  Folder,
  FolderPlus,
  Plus,
  Search,
} from 'lucide-react';
import { usePlatform } from '../app/providers/PlatformProvider';
import { APP_ROUTES } from '../app/routes';
import { getLocalTodayIso, shiftIsoDate } from '../lib/format';
import { Modal } from './ui/Modal';

interface CommandPaletteProps {
  isOpen: boolean;
  onClose: () => void;
}

interface PaletteItem {
  id: string;
  label: string;
  group: string;
  kind: 'route' | 'workspace' | 'tracker' | 'date' | 'action';
  path?: string;
  action?: () => void;
  Icon: typeof Search;
}

const ISO_DATE_RE = /^\d{4}-\d{2}-\d{2}$/;

function isValidIsoDate(value: string): boolean {
  if (!ISO_DATE_RE.test(value)) return false;
  const parts = value.split('-').map(Number);
  const y = parts[0] ?? 0;
  const m = parts[1] ?? 0;
  const d = parts[2] ?? 0;
  if (y < 2000 || y > 2100 || m < 1 || m > 12 || d < 1 || d > 31) return false;
  const dt = new Date(Date.UTC(y, m - 1, d));
  return dt.toISOString().slice(0, 10) === value;
}

function CommandPaletteBody({ onClose }: { onClose: () => void }) {
  const [query, setQuery] = useState('');
  const [selectedIndex, setSelectedIndex] = useState(0);
  const inputRef = useRef<HTMLInputElement | null>(null);
  const navigate = useNavigate();
  const { workspaces, standardTrackers, userTimezone, openAddTracker, openCreateWorkspace } =
    usePlatform();

  // Never indexes private trackers or Private Vault entries (ARD-11, ARD-07).
  const allItems = useMemo<PaletteItem[]>(() => {
    const todayIso = getLocalTodayIso(userTimezone);
    const yesterdayIso = shiftIsoDate(todayIso, -1);

    const actions: PaletteItem[] = [
      {
        id: 'action-add-tracker',
        label: 'Add Tracker',
        group: 'Quick Action',
        kind: 'action',
        action: openAddTracker,
        Icon: Plus,
      },
      {
        id: 'action-create-workspace',
        label: 'Create Workspace',
        group: 'Quick Action',
        kind: 'action',
        action: openCreateWorkspace,
        Icon: FolderPlus,
      },
    ];
    const dateJumps: PaletteItem[] = [
      {
        id: 'date-today',
        label: `Today (${todayIso})`,
        group: 'Date Jump',
        kind: 'date',
        path: `/daily/${todayIso}`,
        Icon: CalendarDays,
      },
      {
        id: 'date-yesterday',
        label: `Yesterday (${yesterdayIso})`,
        group: 'Date Jump',
        kind: 'date',
        path: `/daily/${yesterdayIso}`,
        Icon: CalendarDays,
      },
      {
        id: 'cal-year',
        label: 'Yearly Activity Heatmap',
        group: 'Calendar',
        kind: 'route',
        path: '/calendar?view=year',
        Icon: CalendarRange,
      },
      {
        id: 'cal-week',
        label: 'Weekly Tracking Matrix',
        group: 'Calendar',
        kind: 'route',
        path: '/calendar?view=week',
        Icon: Calendar,
      },
    ];
    const routes: PaletteItem[] = APP_ROUTES.map((r) => ({
      id: `route-${r.path}`,
      label: r.label,
      group: r.group,
      kind: 'route',
      path: r.path,
      Icon: r.icon,
    }));
    const trackerItems: PaletteItem[] = standardTrackers
      .filter((t) => t.visibility === 'standard' && !t.is_archived)
      .map((t) => ({
        id: `tracker-${t.id}`,
        label: t.name,
        group: 'Standard Trackers',
        kind: 'tracker',
        path: `/trackers/${t.id}`,
        Icon: Activity,
      }));
    const wsItems: PaletteItem[] = workspaces.map((w) => ({
      id: `ws-${w.id}`,
      label: w.name,
      group: 'My Workspaces',
      kind: 'workspace',
      path: `/w/${w.slug}`,
      Icon: Folder,
    }));
    return [...actions, ...dateJumps, ...trackerItems, ...wsItems, ...routes];
  }, [workspaces, standardTrackers, userTimezone, openAddTracker, openCreateWorkspace]);

  const filtered = useMemo(() => {
    const trimmed = query.trim();
    const normalized = trimmed.toLowerCase();
    const base = !normalized
      ? allItems
      : allItems.filter(
          (item) =>
            item.label.toLowerCase().includes(normalized) ||
            item.group.toLowerCase().includes(normalized),
        );
    if (isValidIsoDate(trimmed)) {
      return [
        {
          id: `jump-${trimmed}`,
          label: `Jump to ${trimmed}`,
          group: 'Date Jump',
          kind: 'date' as const,
          path: `/daily/${trimmed}`,
          Icon: CalendarDays,
        },
        ...base,
      ];
    }
    return base;
  }, [query, allItems]);

  useEffect(() => {
    requestAnimationFrame(() => inputRef.current?.focus());
  }, []);

  const handleSelect = (item: PaletteItem) => {
    onClose();
    if (item.action) {
      item.action();
    } else if (item.path) {
      navigate(item.path);
    }
  };

  return (
    <div className="flex flex-col gap-3">
      <div className="relative">
        <Search
          className="text-text-muted pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2"
          aria-hidden="true"
        />
        <input
          ref={inputRef}
          type="text"
          value={query}
          onChange={(event) => {
            setQuery(event.target.value);
            setSelectedIndex(0);
          }}
          onKeyDown={(event) => {
            if (event.key === 'ArrowDown') {
              event.preventDefault();
              setSelectedIndex((prev) =>
                filtered.length === 0 ? 0 : (prev + 1) % filtered.length,
              );
            } else if (event.key === 'ArrowUp') {
              event.preventDefault();
              setSelectedIndex((prev) =>
                filtered.length === 0 ? 0 : (prev - 1 + filtered.length) % filtered.length,
              );
            } else if (event.key === 'Enter') {
              const chosen = filtered[selectedIndex];
              if (chosen) {
                event.preventDefault();
                handleSelect(chosen);
              }
            }
          }}
          placeholder="Search trackers, workspaces, pages, or YYYY-MM-DD..."
          aria-label="Search routes"
          className="bg-surface border-border-default text-text-primary placeholder:text-text-muted focus:border-accent-hover h-10 w-full rounded-[var(--radius-sm)] border pr-3 pl-9 text-sm"
        />
      </div>

      <div role="listbox" aria-label="Routes" className="max-h-72 overflow-y-auto">
        {filtered.length === 0 ? (
          <p className="text-text-muted px-3 py-6 text-center text-sm">No matching items.</p>
        ) : (
          <ul className="flex flex-col gap-1">
            {filtered.map((item, idx) => {
              const Icon = item.Icon;
              const isSelected = idx === selectedIndex;
              return (
                <li key={item.id}>
                  <button
                    type="button"
                    role="option"
                    aria-selected={isSelected}
                    onMouseEnter={() => setSelectedIndex(idx)}
                    onClick={() => handleSelect(item)}
                    className={`flex w-full items-center gap-3 rounded-[var(--radius-sm)] px-3 py-2 text-left text-sm transition-colors ${
                      isSelected
                        ? 'bg-accent-soft text-text-primary'
                        : 'text-text-secondary hover:bg-surface-hover hover:text-text-primary'
                    }`}
                  >
                    <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                    <span className="flex-1 truncate font-medium">{item.label}</span>
                    <span className="text-text-muted text-xs">{item.group}</span>
                  </button>
                </li>
              );
            })}
          </ul>
        )}
      </div>

      <p className="text-text-muted border-border-subtle border-t pt-2 text-[11px]">
        ↑/↓ &amp; Enter navigate · Esc close · Shortcuts: G D Dashboard, G C Calendar, G T Trackers,
        G S Scoring, G A Analytics, [ Sidebar. Private trackers are never indexed.
      </p>
    </div>
  );
}

export function CommandPalette({ isOpen, onClose }: CommandPaletteProps) {
  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Quick Navigation" maxWidthClass="max-w-md">
      {isOpen && <CommandPaletteBody onClose={onClose} />}
    </Modal>
  );
}
