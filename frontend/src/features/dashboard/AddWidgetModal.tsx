import { useState, type FormEvent } from 'react';
import { Button } from '../../components/ui/Button';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Input } from '../../components/ui/Input';
import { Modal } from '../../components/ui/Modal';
import { Select } from '../../components/ui/Select';
import type {
  TrackerRead,
  WidgetCreate,
  WidgetSize,
  WidgetType,
  WorkspaceRead,
} from '../../lib/platformTypes';

interface AddWidgetModalProps {
  isOpen: boolean;
  standardTrackers: TrackerRead[];
  workspaces: WorkspaceRead[];
  nextSortOrder: number;
  submitting: boolean;
  error: { message: string; requestId: string | null } | null;
  onClose: () => void;
  onCreate: (payload: WidgetCreate) => void;
}

const WIDGET_OPTIONS: Array<{ value: WidgetType; label: string; description: string }> = [
  {
    value: 'calendar_heatmap',
    label: 'Activity Heatmap',
    description: 'Compact 13-week heatmap for overall activity or a standard tracker.',
  },
  {
    value: 'tracker_kpi',
    label: 'Tracker KPI',
    description: 'Today status, 7d/30d logged count, and streak for a standard tracker.',
  },
  {
    value: 'tracker_quick_log',
    label: 'Tracker Quick Log',
    description: 'One-click entry logging card for a standard tracker.',
  },
  {
    value: 'workspace_summary',
    label: 'Workspace Summary',
    description: 'Activity overview for one workspace or all active workspaces.',
  },
  {
    value: 'analytics_trend',
    label: 'Performance Trend',
    description: 'Compact 7d or 30d Daily Performance Score chart with honest missing-data gaps.',
  },
  {
    value: 'streak_xp',
    label: 'Level, XP & Streak',
    description: 'Live level progress, XP total, active streak with grace token, and achievements.',
  },
  {
    value: 'daily_notes',
    label: 'Recent Calendar Notes',
    description: 'Latest notes from your overall calendar marks (excludes private trackers).',
  },
  {
    value: 'score_ring',
    label: 'Daily Score Ring',
    description: 'Live v2.0.0 Daily Performance Score, coverage %, and partial-data indicator.',
  },
];

export function AddWidgetModal({
  isOpen,
  standardTrackers,
  workspaces,
  nextSortOrder,
  submitting,
  error,
  onClose,
  onCreate,
}: AddWidgetModalProps) {
  const [widgetType, setWidgetType] = useState<WidgetType>('tracker_kpi');
  const [titleOverride, setTitleOverride] = useState('');
  const [size, setSize] = useState<WidgetSize>('md');
  const [isPinned, setIsPinned] = useState(false);
  const [trackerId, setTrackerId] = useState('');
  const [workspaceId, setWorkspaceId] = useState('');
  const [trendWindow, setTrendWindow] = useState<'7d' | '30d'>('30d');
  const [localError, setLocalError] = useState<string | null>(null);

  const needsTracker = widgetType === 'tracker_kpi' || widgetType === 'tracker_quick_log';
  const optionalTracker = widgetType === 'calendar_heatmap';
  const optionalWorkspace = widgetType === 'workspace_summary';
  const isTrend = widgetType === 'analytics_trend';
  const selectedMeta = WIDGET_OPTIONS.find((o) => o.value === widgetType);

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setLocalError(null);
    if (needsTracker && !trackerId) {
      setLocalError('Select a standard tracker for this widget.');
      return;
    }
    const config: Record<string, unknown> = {};
    if ((needsTracker || optionalTracker) && trackerId) {
      config.tracker_id = trackerId;
    }
    if (optionalWorkspace && workspaceId) {
      config.workspace_id = workspaceId;
    }
    if (isTrend) {
      config.window = trendWindow;
    }
    onCreate({
      widget_type: widgetType,
      title_override: titleOverride.trim() || null,
      config_json: config,
      is_pinned: isPinned,
      size,
      sort_order: nextSortOrder,
    });
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Add Dashboard Widget" maxWidthClass="max-w-md">
      <form onSubmit={handleSubmit} className="flex flex-col gap-3.5">
        {(error || localError) && (
          <ErrorBanner
            title="Could not add widget"
            message={localError ?? error?.message ?? 'Invalid widget configuration.'}
            requestId={error?.requestId}
          />
        )}

        <Select
          label="Widget type"
          value={widgetType}
          onChange={(e) => {
            setWidgetType(e.target.value as WidgetType);
            setTrackerId('');
            setWorkspaceId('');
            setLocalError(null);
          }}
        >
          {WIDGET_OPTIONS.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </Select>
        {selectedMeta && (
          <p className="text-text-muted -mt-2 text-[11px]">{selectedMeta.description}</p>
        )}

        {(needsTracker || optionalTracker) && (
          <Select
            label={needsTracker ? 'Standard tracker' : 'Tracker scope (optional)'}
            value={trackerId}
            onChange={(e) => {
              setTrackerId(e.target.value);
              setLocalError(null);
            }}
          >
            <option value="">
              {needsTracker ? 'Select a tracker...' : 'Overall Activity (excl. private)'}
            </option>
            {standardTrackers.map((t) => (
              <option key={t.id} value={t.id}>
                {t.name}
              </option>
            ))}
          </Select>
        )}

        {optionalWorkspace && (
          <Select
            label="Workspace scope (optional)"
            value={workspaceId}
            onChange={(e) => setWorkspaceId(e.target.value)}
          >
            <option value="">All active workspaces</option>
            {workspaces.map((ws) => (
              <option key={ws.id} value={ws.id}>
                {ws.name}
              </option>
            ))}
          </Select>
        )}

        {isTrend && (
          <Select
            label="Trend window"
            value={trendWindow}
            onChange={(e) => setTrendWindow(e.target.value as '7d' | '30d')}
          >
            <option value="7d">Last 7 days</option>
            <option value="30d">Last 30 days</option>
          </Select>
        )}

        <Input
          label="Custom title (optional)"
          value={titleOverride}
          maxLength={80}
          onChange={(e) => setTitleOverride(e.target.value)}
          placeholder="Leave blank for default title"
        />

        <div className="grid grid-cols-2 gap-3">
          <Select
            label="Size preset"
            value={size}
            onChange={(e) => setSize(e.target.value as WidgetSize)}
          >
            <option value="sm">Small (1/3 row)</option>
            <option value="md">Medium (1/2 row)</option>
            <option value="lg">Large (Full row)</option>
          </Select>
          <label className="text-text-secondary mt-5 inline-flex cursor-pointer items-center gap-2 text-xs">
            <input
              type="checkbox"
              checked={isPinned}
              onChange={(e) => setIsPinned(e.target.checked)}
              className="accent-accent"
            />
            Pin to top
          </label>
        </div>

        <p className="text-text-muted text-[11px]">
          Private trackers are excluded from Dashboard widgets by design (ARD-11).
        </p>

        <div className="flex justify-end gap-2 pt-1">
          <Button type="button" variant="secondary" size="sm" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" variant="primary" size="sm" isLoading={submitting}>
            Add Widget
          </Button>
        </div>
      </form>
    </Modal>
  );
}
