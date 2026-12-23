import { useCallback, useEffect, useState } from 'react';
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router';
import { Archive, Lock, Plus, RotateCcw, Trash2 } from 'lucide-react';
import { usePlatform } from '../../app/providers/PlatformProvider';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { EmptyState } from '../../components/ui/EmptyState';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Skeleton } from '../../components/ui/Skeleton';
import { apiClient } from '../../lib/apiClient';
import { extractErrorMessage } from '../../lib/errors';
import { resolveColorHex, type TrackerRead } from '../../lib/platformTypes';
import { TemplateGallery } from '../templates/TemplateGallery';
import { DeleteTrackerConfirmModal } from './DeleteTrackerConfirmModal';
import { QuickLogEntryModal } from './QuickLogEntryModal';

type StudioTab = 'active' | 'templates' | 'private' | 'archived';

export function TrackersStudioPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const location = useLocation();
  const navigate = useNavigate();
  const { hidePrivateMode, openAddTracker, refreshPlatform } = usePlatform();

  useEffect(() => {
    if (location.pathname === '/trackers/new') {
      openAddTracker();
      navigate('/trackers', { replace: true });
    }
  }, [location.pathname, openAddTracker, navigate]);

  const rawParamTab = searchParams.get('tab') as StudioTab | null;
  const tab: StudioTab =
    rawParamTab && ['active', 'templates', 'private', 'archived'].includes(rawParamTab)
      ? rawParamTab === 'private' && hidePrivateMode
        ? 'active'
        : rawParamTab
      : 'active';
  const [trackers, setTrackers] = useState<TrackerRead[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ message: string; requestId: string | null } | null>(null);
  const [quickLog, setQuickLog] = useState<TrackerRead | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<TrackerRead | null>(null);
  const [deleting, setDeleting] = useState(false);

  const loadTrackers = useCallback(async () => {
    if (tab === 'templates') {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      if (tab === 'active') {
        setTrackers(
          await apiClient.listTrackers({ includeArchived: false, visibility: 'standard' }),
        );
      } else if (tab === 'private') {
        setTrackers(
          await apiClient.listTrackers({ includeArchived: false, visibility: 'private' }),
        );
      } else {
        const all = await apiClient.listTrackers({
          includeArchived: true,
          includePrivate: !hidePrivateMode,
        });
        setTrackers(all.filter((t) => t.is_archived));
      }
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [tab, hidePrivateMode]);

  useEffect(() => {
    if (tab === 'templates') return;
    let active = true;
    const fetchList = async () => {
      try {
        let rows: TrackerRead[];
        if (tab === 'active') {
          rows = await apiClient.listTrackers({ includeArchived: false, visibility: 'standard' });
        } else if (tab === 'private') {
          rows = await apiClient.listTrackers({ includeArchived: false, visibility: 'private' });
        } else {
          const all = await apiClient.listTrackers({
            includeArchived: true,
            includePrivate: !hidePrivateMode,
          });
          rows = all.filter((t) => t.is_archived);
        }
        if (!active) return;
        setTrackers(rows);
        setError(null);
      } catch (err) {
        if (active) setError(extractErrorMessage(err));
      } finally {
        if (active) setLoading(false);
      }
    };
    void fetchList();
    return () => {
      active = false;
    };
  }, [tab, hidePrivateMode]);

  const switchTab = (next: StudioTab) => {
    setSearchParams(next === 'active' ? {} : { tab: next }, { replace: true });
  };

  const handleArchive = async (tracker: TrackerRead) => {
    await apiClient.archiveTracker(tracker.id);
    await refreshPlatform();
    await loadTrackers();
  };

  const handleRestore = async (tracker: TrackerRead) => {
    await apiClient.restoreTracker(tracker.id);
    await refreshPlatform();
    await loadTrackers();
  };

  const handleConfirmDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await apiClient.deleteTracker(deleteTarget.id);
      setDeleteTarget(null);
      await refreshPlatform();
      await loadTrackers();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setDeleting(false);
    }
  };

  const tabs: { key: StudioTab; label: string }[] = [
    { key: 'active', label: 'Active' },
    { key: 'templates', label: 'Templates' },
    ...(!hidePrivateMode ? [{ key: 'private' as const, label: 'Private' }] : []),
    { key: 'archived', label: 'Archived' },
  ];

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-text-primary text-lg font-semibold">Tracker Studio</h2>
          <p className="text-text-muted text-xs">
            Create custom Manual Input or Yes/No trackers, browse starter templates, or manage
            archived history.
          </p>
        </div>
        <Button variant="primary" size="sm" onClick={openAddTracker}>
          <Plus className="h-3.5 w-3.5" aria-hidden="true" />
          Add Tracker
        </Button>
      </div>

      <div
        role="tablist"
        aria-label="Tracker studio sections"
        className="border-border-subtle flex gap-1 border-b"
      >
        {tabs.map((item) => (
          <button
            key={item.key}
            role="tab"
            type="button"
            aria-selected={tab === item.key}
            onClick={() => switchTab(item.key)}
            className={`border-b-2 px-3 py-2 text-xs font-medium transition-colors ${
              tab === item.key
                ? 'border-accent text-text-primary'
                : 'border-transparent text-text-muted hover:text-text-primary'
            }`}
          >
            {item.key === 'private' && (
              <Lock className="mr-1 inline h-3 w-3 align-[-1px]" aria-hidden="true" />
            )}
            {item.label}
          </button>
        ))}
      </div>

      {error && (
        <ErrorBanner
          title="Tracker Studio error"
          message={error.message}
          requestId={error.requestId}
        />
      )}

      {tab === 'templates' ? (
        <TemplateGallery />
      ) : loading ? (
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
          <Skeleton className="h-28 w-full" />
          <Skeleton className="h-28 w-full" />
        </div>
      ) : trackers.length === 0 ? (
        <EmptyState
          title={
            tab === 'active'
              ? 'No active trackers yet'
              : tab === 'private'
                ? 'No private trackers'
                : 'No archived trackers'
          }
          description={
            tab === 'active'
              ? 'Build a custom tracker or install one of the 10 optional starter templates.'
              : tab === 'private'
                ? 'Private trackers stay excluded from Overall Calendar, Dashboard, and Cmd/Ctrl+K.'
                : 'Archived trackers preserve all entries and can be restored anytime.'
          }
          action={
            tab === 'active' ? (
              <div className="flex gap-2">
                <Button variant="primary" size="sm" onClick={openAddTracker}>
                  Add Tracker
                </Button>
                <Button variant="secondary" size="sm" onClick={() => switchTab('templates')}>
                  Browse Templates
                </Button>
              </div>
            ) : undefined
          }
        />
      ) : (
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {trackers.map((t) => (
            <Card key={t.id} className="flex flex-col justify-between gap-3 p-4">
              <div className="space-y-1.5">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex min-w-0 items-center gap-2">
                    <span
                      className="h-2.5 w-2.5 shrink-0 rounded-full"
                      style={{ backgroundColor: resolveColorHex(t.color_token) }}
                    />
                    <Link
                      to={`/trackers/${t.id}`}
                      className="text-text-primary hover:text-accent-hover truncate text-sm font-semibold"
                    >
                      {t.name}
                    </Link>
                  </div>
                  <div className="flex shrink-0 gap-1">
                    {t.visibility === 'private' && <Badge tone="steady">Private</Badge>}
                    <Badge tone="neutral">
                      {t.tracking_mode === 'yes_no' ? 'Yes/No' : 'Manual'}
                    </Badge>
                  </div>
                </div>
                {t.description && (
                  <p className="text-text-muted line-clamp-2 text-xs">{t.description}</p>
                )}
                <p className="text-text-muted text-[11px]">
                  <span className="metric-value text-text-secondary">{t.entry_count}</span> entries
                  · {t.entry_mode === 'multi_entry' ? 'Multi-entry' : 'Single daily'}
                </p>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                <div className="flex gap-1.5">
                  {!t.is_archived && (
                    <Button variant="primary" size="sm" onClick={() => setQuickLog(t)}>
                      Log
                    </Button>
                  )}
                  <Button
                    variant="secondary"
                    size="sm"
                    onClick={() => navigate(`/trackers/${t.id}`)}
                  >
                    Open
                  </Button>
                </div>
                <div className="flex gap-1">
                  {t.is_archived ? (
                    <Button
                      variant="ghost"
                      size="sm"
                      aria-label={`Restore ${t.name}`}
                      onClick={() => void handleRestore(t)}
                    >
                      <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
                    </Button>
                  ) : (
                    <Button
                      variant="ghost"
                      size="sm"
                      aria-label={`Archive ${t.name}`}
                      onClick={() => void handleArchive(t)}
                    >
                      <Archive className="h-3.5 w-3.5" aria-hidden="true" />
                    </Button>
                  )}
                  <Button
                    variant="ghost"
                    size="sm"
                    aria-label={`Delete ${t.name}`}
                    onClick={() => setDeleteTarget(t)}
                  >
                    <Trash2 className="text-danger h-3.5 w-3.5" aria-hidden="true" />
                  </Button>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}

      {quickLog && (
        <QuickLogEntryModal
          isOpen={true}
          tracker={quickLog}
          defaultDate={new Date().toISOString().slice(0, 10)}
          onClose={() => setQuickLog(null)}
          onSaved={() => {
            setQuickLog(null);
            void loadTrackers();
          }}
        />
      )}

      {deleteTarget && (
        <DeleteTrackerConfirmModal
          isOpen={true}
          tracker={deleteTarget}
          deleting={deleting}
          onClose={() => setDeleteTarget(null)}
          onArchiveInstead={() => {
            const target = deleteTarget;
            setDeleteTarget(null);
            void handleArchive(target);
          }}
          onConfirmDelete={() => void handleConfirmDelete()}
        />
      )}
    </div>
  );
}
