import type { ReactNode } from 'react';
import { ArrowDown, ArrowUp, Pin, PinOff, Trash2 } from 'lucide-react';
import { Card } from '../../components/ui/Card';
import type { DashboardWidgetRead, WidgetSize } from '../../lib/platformTypes';

interface WidgetCardProps {
  widget: DashboardWidgetRead;
  title: string;
  customizeMode: boolean;
  isFirst: boolean;
  isLast: boolean;
  busy?: boolean;
  onTogglePin: (widget: DashboardWidgetRead) => void;
  onResize: (widget: DashboardWidgetRead, size: WidgetSize) => void;
  onMove: (widget: DashboardWidgetRead, direction: 'up' | 'down') => void;
  onRemove: (widget: DashboardWidgetRead) => void;
  headerAction?: ReactNode;
  children: ReactNode;
}

const SIZE_CLASSES: Record<WidgetSize, string> = {
  sm: 'md:col-span-1 lg:col-span-4',
  md: 'md:col-span-2 lg:col-span-6',
  lg: 'md:col-span-2 lg:col-span-12',
};

export function WidgetCard({
  widget,
  title,
  customizeMode,
  isFirst,
  isLast,
  busy = false,
  onTogglePin,
  onResize,
  onMove,
  onRemove,
  headerAction,
  children,
}: WidgetCardProps) {
  return (
    <Card
      className={`flex flex-col gap-3 p-4 ${SIZE_CLASSES[widget.size]} ${
        widget.is_pinned ? 'border-accent/40' : ''
      }`}
      data-widget-type={widget.widget_type}
      data-widget-size={widget.size}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex min-w-0 items-center gap-2">
          {widget.is_pinned && (
            <Pin className="text-accent-hover h-3.5 w-3.5 shrink-0" aria-label="Pinned widget" />
          )}
          <h3 className="text-text-primary truncate text-sm font-semibold">{title}</h3>
        </div>
        {!customizeMode && headerAction}
      </div>

      {customizeMode && (
        <div
          className="bg-surface-elevated border-border-subtle flex flex-wrap items-center justify-between gap-2 rounded-[var(--radius-sm)] border px-2 py-1.5"
          aria-label={`Customize ${title}`}
        >
          <div className="inline-flex items-center gap-1" role="group" aria-label="Widget size">
            {(['sm', 'md', 'lg'] as const).map((sz) => (
              <button
                key={sz}
                type="button"
                disabled={busy}
                aria-label={`Set ${title} size to ${sz.toUpperCase()}`}
                aria-pressed={widget.size === sz}
                onClick={() => onResize(widget, sz)}
                className={`rounded px-2 py-0.5 text-[10px] font-semibold uppercase transition-colors ${
                  widget.size === sz
                    ? 'bg-accent text-white'
                    : 'text-text-muted hover:bg-surface-hover hover:text-text-primary'
                }`}
              >
                {sz}
              </button>
            ))}
          </div>
          <div className="flex items-center gap-1">
            <button
              type="button"
              disabled={busy}
              aria-label={widget.is_pinned ? `Unpin ${title}` : `Pin ${title}`}
              onClick={() => onTogglePin(widget)}
              className="text-text-secondary hover:bg-surface-hover hover:text-text-primary rounded p-1 transition-colors disabled:opacity-50"
            >
              {widget.is_pinned ? (
                <PinOff className="h-3.5 w-3.5" aria-hidden="true" />
              ) : (
                <Pin className="h-3.5 w-3.5" aria-hidden="true" />
              )}
            </button>
            <button
              type="button"
              disabled={busy || isFirst}
              aria-label={`Move ${title} up`}
              onClick={() => onMove(widget, 'up')}
              className="text-text-secondary hover:bg-surface-hover hover:text-text-primary rounded p-1 transition-colors disabled:opacity-30"
            >
              <ArrowUp className="h-3.5 w-3.5" aria-hidden="true" />
            </button>
            <button
              type="button"
              disabled={busy || isLast}
              aria-label={`Move ${title} down`}
              onClick={() => onMove(widget, 'down')}
              className="text-text-secondary hover:bg-surface-hover hover:text-text-primary rounded p-1 transition-colors disabled:opacity-30"
            >
              <ArrowDown className="h-3.5 w-3.5" aria-hidden="true" />
            </button>
            <button
              type="button"
              disabled={busy}
              aria-label={`Remove ${title}`}
              onClick={() => onRemove(widget)}
              className="text-danger hover:bg-danger/10 rounded p-1 transition-colors disabled:opacity-50"
            >
              <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
            </button>
          </div>
        </div>
      )}

      <div className="min-w-0 flex-1">{children}</div>
    </Card>
  );
}
