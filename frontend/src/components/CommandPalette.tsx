import { useEffect, useMemo, useRef, useState } from 'react';
import { useNavigate } from 'react-router';
import { Search } from 'lucide-react';
import { APP_ROUTES } from '../app/routes';
import { Modal } from './ui/Modal';

interface CommandPaletteProps {
  isOpen: boolean;
  onClose: () => void;
}

function CommandPaletteBody({ onClose }: { onClose: () => void }) {
  const [query, setQuery] = useState('');
  const [selectedIndex, setSelectedIndex] = useState(0);
  const inputRef = useRef<HTMLInputElement | null>(null);
  const navigate = useNavigate();

  // Matches label and group only — never indexes Private Vault items or descriptions.
  const filteredRoutes = useMemo(() => {
    const normalized = query.trim().toLowerCase();
    if (!normalized) return APP_ROUTES;
    return APP_ROUTES.filter(
      (route) =>
        route.label.toLowerCase().includes(normalized) ||
        route.group.toLowerCase().includes(normalized),
    );
  }, [query]);

  useEffect(() => {
    requestAnimationFrame(() => inputRef.current?.focus());
  }, []);

  const handleSelect = (path: string) => {
    navigate(path);
    onClose();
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
                filteredRoutes.length === 0 ? 0 : (prev + 1) % filteredRoutes.length,
              );
            } else if (event.key === 'ArrowUp') {
              event.preventDefault();
              setSelectedIndex((prev) =>
                filteredRoutes.length === 0
                  ? 0
                  : (prev - 1 + filteredRoutes.length) % filteredRoutes.length,
              );
            } else if (event.key === 'Enter') {
              const chosen = filteredRoutes[selectedIndex];
              if (chosen) {
                event.preventDefault();
                handleSelect(chosen.path);
              }
            }
          }}
          placeholder="Jump to a page..."
          aria-label="Search routes"
          className="bg-surface border-border-default text-text-primary placeholder:text-text-muted focus:border-accent-hover h-10 w-full rounded-[var(--radius-sm)] border pr-3 pl-9 text-sm"
        />
      </div>

      <div role="listbox" aria-label="Routes" className="max-h-72 overflow-y-auto">
        {filteredRoutes.length === 0 ? (
          <p className="text-text-muted px-3 py-6 text-center text-sm">No matching routes.</p>
        ) : (
          <ul className="flex flex-col gap-1">
            {filteredRoutes.map((route, idx) => {
              const Icon = route.icon;
              const isSelected = idx === selectedIndex;
              return (
                <li key={route.path}>
                  <button
                    type="button"
                    role="option"
                    aria-selected={isSelected}
                    onMouseEnter={() => setSelectedIndex(idx)}
                    onClick={() => handleSelect(route.path)}
                    className={`flex w-full items-center gap-3 rounded-[var(--radius-sm)] px-3 py-2 text-left text-sm transition-colors ${
                      isSelected
                        ? 'bg-accent-soft text-text-primary'
                        : 'text-text-secondary hover:bg-surface-hover hover:text-text-primary'
                    }`}
                  >
                    <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                    <span className="flex-1 truncate font-medium">{route.label}</span>
                    <span className="text-text-muted text-xs">{route.group}</span>
                  </button>
                </li>
              );
            })}
          </ul>
        )}
      </div>

      <p className="text-text-muted border-border-subtle border-t pt-2 text-[11px]">
        Use ↑/↓ and Enter to navigate, Esc to close. Private Vault entries are never indexed.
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
