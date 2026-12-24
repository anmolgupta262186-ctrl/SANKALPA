import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router';
import {
  ArrowRight,
  Calendar,
  FolderPlus,
  LayoutGrid,
  Plus,
  RotateCcw,
  SlidersHorizontal,
} from 'lucide-react';
import { usePlatform } from '../../app/providers/PlatformProvider';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Skeleton } from '../../components/ui/Skeleton';
import { apiClient } from '../../lib/apiClient';
import { extractErrorMessage } from '../../lib/errors';
import { getLocalTodayIso } from '../../lib/format';
import {
  resolveColorHex,
  type DashboardTodayRead,
  type DashboardWidgetRead,
  type TrackerRead,
  type WidgetCreate,
  type WidgetSize,
} from '../../lib/platformTypes';
import { OnboardingChoiceCard } from '../onboarding/OnboardingChoiceCard';
import { QuickLogEntryModal } from '../trackers/QuickLogEntryModal';
import { AddWidgetModal } from './AddWidgetModal';
import { DashboardWidgetBody } from './DashboardWidgets';
import { getWidgetTitle } from './widgetUtils';
import { WidgetCard } from './WidgetCard';

export function DashboardPage() {
  const {
    standardTrackers,
    workspaces,
    userTimezone,
    openAddTracker,
    openCreateWorkspace,
    refreshPlatform,
  } = usePlatform();

  const [dashboard, setDashboard] = useState<DashboardTodayRead | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ message: string; requestId: string | null } | null>(null);
  const [customizeMode, setCustomizeMode] = useState(false);
  const [widgetBusy, setWidgetBusy] = useState(false);
  const [addWidgetOpen, setAddWidgetOpen] = useState(false);
  const [addWidgetError, setAddWidgetError] = useState<{
    message: string;
    requestId: string | null;
  } | null>(null);
  const [quickLogTracker, setQuickLogTracker] = useState<TrackerRead | null>(null);

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiClient.getDashboardToday();
      setDashboard(res);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    const run = async () => {
      try {
        const res = await apiClient.getDashboardToday();
        if (!active) return;
        setDashboard(res);
        setError(null);
      } catch (err) {
        if (!active) return;
        setError(extractErrorMessage(err));
      } finally {
        if (active) setLoading(false);
      }
    };
    void run();
    return () => {
      active = false;
    };
  }, []);

  const todayIso = dashboard?.today ?? getLocalTodayIso(userTimezone);

  const handleAddWidget = async (payload: WidgetCreate) => {
    setWidgetBusy(true);
    setAddWidgetError(null);
    try {
      await apiClient.createDashboardWidget(payload);
      setAddWidgetOpen(false);
      await loadDashboard();
    } catch (err) {
      setAddWidgetError(extractErrorMessage(err));
    } finally {
      setWidgetBusy(false);
    }
  };

  const handleTogglePin = async (widget: DashboardWidgetRead) => {
    setWidgetBusy(true);
    setError(null);
    try {
      await apiClient.updateDashboardWidget(widget.id, {
        version: widget.version,
        is_pinned: !widget.is_pinned,
      });
      await loadDashboard();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setWidgetBusy(false);
    }
  };

  const handleResize = async (widget: DashboardWidgetRead, size: WidgetSize) => {
    if (widget.size === size) return;
    setWidgetBusy(true);
    setError(null);
    try {
      await apiClient.updateDashboardWidget(widget.id, {
        version: widget.version,
        size,
      });
      await loadDashboard();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setWidgetBusy(false);
    }
  };

  const handleMove = async (widget: DashboardWidgetRead, direction: 'up' | 'down') => {
    if (!dashboard) return;
    const widgets = dashboard.widgets;
    const idx = widgets.findIndex((w) => w.id === widget.id);
    if (idx === -1) return;
    const targetIdx = direction === 'up' ? idx - 1 : idx + 1;
    if (targetIdx < 0 || targetIdx >= widgets.length) return;
    const reordered = [...widgets];
    const [moved] = reordered.splice(idx, 1);
    if (!moved) return;
    reordered.splice(targetIdx, 0, moved);
    setWidgetBusy(true);
    setError(null);
    try {
      await apiClient.reorderDashboardWidgets(reordered.map((w) => w.id));
      await loadDashboard();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setWidgetBusy(false);
    }
  };

  const handleRemove = async (widget: DashboardWidgetRead) => {
    setWidgetBusy(true);
    setError(null);
    try {
      await apiClient.deleteDashboardWidget(widget.id);
      await loadDashboard();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setWidgetBusy(false);
    }
  };

  const handleResetDefaults = async () => {
    setWidgetBusy(true);
    setError(null);
    try {
      await apiClient.resetDashboardWidgets();
      await loadDashboard();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setWidgetBusy(false);
    }
  };

  const widgets = dashboard?.widgets ?? [];

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-text-primary text-lg font-semibold tracking-tight">Dashboard</h2>
          <p className="text-text-muted text-xs">
            Today is <span className="metric-value text-text-secondary">{todayIso}</span>
            {dashboard?.timezone ? ` (${dashboard.timezone})` : ''} · Calm command centre ·
            Local-first
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button
            variant={customizeMode ? 'primary' : 'secondary'}
            size="sm"
            onClick={() => setCustomizeMode((prev) => !prev)}
          >
            <SlidersHorizontal className="h-3.5 w-3.5" aria-hidden="true" />
            {customizeMode ? 'Done' : 'Customize'}
          </Button>
          <Link
            to="/calendar"
            className="bg-surface border-border-default text-text-secondary hover:bg-surface-hover hover:text-text-primary inline-flex h-8 items-center gap-1.5 rounded-[var(--radius-sm)] border px-3 text-xs font-medium transition-colors"
          >
            <Calendar className="h-3.5 w-3.5" aria-hidden="true" />
            Calendar
          </Link>
          <Button variant="secondary" size="sm" onClick={openCreateWorkspace}>
            <FolderPlus className="h-3.5 w-3.5" aria-hidden="true" />
            Create Workspace
          </Button>
          <Button variant="primary" size="sm" onClick={openAddTracker}>
            <Plus className="h-3.5 w-3.5" aria-hidden="true" />
            Add Tracker
          </Button>
        </div>
      </div>

      {customizeMode && (
        <div
          role="region"
          aria-label="Dashboard customization controls"
          className="bg-surface-elevated border-accent/30 flex flex-wrap items-center justify-between gap-3 rounded-[var(--radius-md)] border px-4 py-2.5 text-xs"
        >
          <div className="flex items-center gap-2">
            <LayoutGrid className="text-accent-hover h-4 w-4 shrink-0" aria-hidden="true" />
            <span className="text-text-secondary">
              Use <strong className="text-text-primary">SM / MD / LG</strong> presets, pin, reorder,
              or remove widgets. Layout saves automatically.
            </span>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <Button
              variant="primary"
              size="sm"
              disabled={widgetBusy}
              onClick={() => {
                setAddWidgetError(null);
                setAddWidgetOpen(true);
              }}
            >
              <Plus className="h-3.5 w-3.5" aria-hidden="true" />
              Add Widget
            </Button>
            <Button
              variant="secondary"
              size="sm"
              disabled={widgetBusy}
              onClick={() => void handleResetDefaults()}
            >
              <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
              Restore Defaults
            </Button>
          </div>
        </div>
      )}

      {error && (
        <ErrorBanner
          title="Could not load dashboard"
          message={error.message}
          requestId={error.requestId}
          onRetry={() => void loadDashboard()}
        />
      )}

      {standardTrackers.length === 0 && (
        <OnboardingChoiceCard
          onAddTracker={openAddTracker}
          onCreateWorkspace={openCreateWorkspace}
        />
      )}

      {loading && !dashboard ? (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-12">
          <Skeleton className="h-44 md:col-span-2 lg:col-span-6" />
          <Skeleton className="h-44 md:col-span-1 lg:col-span-4" />
          <Skeleton className="h-40 md:col-span-2 lg:col-span-12" />
        </div>
      ) : dashboard ? (
        widgets.length === 0 ? (
          <Card className="flex flex-col items-center gap-3 p-8 text-center">
            <p className="text-text-primary text-sm font-semibold">No dashboard widgets</p>
            <p className="text-text-muted text-xs">
              Add a widget or restore the default calm layout.
            </p>
            <div className="flex flex-wrap gap-2">
              <Button
                variant="primary"
                size="sm"
                onClick={() => {
                  setAddWidgetError(null);
                  setAddWidgetOpen(true);
                }}
              >
                Add Widget
              </Button>
              <Button variant="secondary" size="sm" onClick={() => void handleResetDefaults()}>
                Restore Defaults
              </Button>
            </div>
          </Card>
        ) : (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-12">
            {widgets.map((widget, idx) => {
              const title = getWidgetTitle(widget, dashboard);
              return (
                <WidgetCard
                  key={widget.id}
                  widget={widget}
                  title={title}
                  customizeMode={customizeMode}
                  isFirst={idx === 0}
                  isLast={idx === widgets.length - 1}
                  busy={widgetBusy}
                  onTogglePin={(w) => void handleTogglePin(w)}
                  onResize={(w, sz) => void handleResize(w, sz)}
                  onMove={(w, dir) => void handleMove(w, dir)}
                  onRemove={(w) => void handleRemove(w)}
                >
                  <DashboardWidgetBody
                    widget={widget}
                    data={dashboard}
                    standardTrackers={standardTrackers}
                    onQuickLog={(t) => setQuickLogTracker(t)}
                  />
                </WidgetCard>
              );
            })}
          </div>
        )
      ) : null}

      {/* Quick access strip for active trackers */}
      {standardTrackers.length > 0 && (
        <Card className="flex flex-col gap-3 p-4">
          <div className="flex items-center justify-between gap-2">
            <h3 className="text-text-primary text-sm font-semibold">Active Trackers</h3>
            <Link
              to="/trackers"
              className="text-accent-hover hover:text-text-primary inline-flex items-center gap-1 text-xs font-medium"
            >
              Open Studio
              <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
            </Link>
          </div>
          <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
            {standardTrackers.slice(0, 6).map((tracker) => (
              <div
                key={tracker.id}
                className="bg-surface-elevated border-border-subtle flex items-center justify-between gap-3 rounded-[var(--radius-md)] border p-3"
              >
                <div className="flex min-w-0 items-center gap-2.5">
                  <span
                    className="h-2.5 w-2.5 shrink-0 rounded-full"
                    style={{ backgroundColor: resolveColorHex(tracker.color_token) }}
                    aria-hidden="true"
                  />
                  <div className="min-w-0">
                    <Link
                      to={`/trackers/${tracker.id}`}
                      className="text-text-primary hover:text-accent-hover block truncate text-sm font-medium"
                    >
                      {tracker.name}
                    </Link>
                    <p className="text-text-muted text-[11px]">
                      {tracker.tracking_mode === 'yes_no' ? 'Yes/No' : 'Manual input'} ·{' '}
                      <span className="metric-value">{tracker.entry_count}</span> entries
                    </p>
                  </div>
                </div>
                <Button variant="secondary" size="sm" onClick={() => setQuickLogTracker(tracker)}>
                  Log
                </Button>
              </div>
            ))}
          </div>
        </Card>
      )}

      <AddWidgetModal
        isOpen={addWidgetOpen}
        standardTrackers={standardTrackers}
        workspaces={workspaces}
        nextSortOrder={widgets.length}
        submitting={widgetBusy}
        error={addWidgetError}
        onClose={() => setAddWidgetOpen(false)}
        onCreate={(payload) => void handleAddWidget(payload)}
      />

      {quickLogTracker && (
        <QuickLogEntryModal
          isOpen={true}
          tracker={quickLogTracker}
          defaultDate={todayIso}
          onClose={() => setQuickLogTracker(null)}
          onSaved={() => {
            setQuickLogTracker(null);
            void refreshPlatform();
            void loadDashboard();
          }}
        />
      )}
    </div>
  );
}
