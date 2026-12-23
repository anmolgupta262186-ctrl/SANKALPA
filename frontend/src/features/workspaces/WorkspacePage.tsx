import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router';
import { Archive, Edit2, FolderPlus, Plus, Trash2 } from 'lucide-react';
import { usePlatform } from '../../app/providers/PlatformProvider';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { EmptyState } from '../../components/ui/EmptyState';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Skeleton } from '../../components/ui/Skeleton';
import { apiClient } from '../../lib/apiClient';
import { extractErrorMessage } from '../../lib/errors';
import {
  resolveColorHex,
  type CategoryRead,
  type TrackerRead,
  type WorkspaceRead,
} from '../../lib/platformTypes';
import { QuickLogEntryModal } from '../trackers/QuickLogEntryModal';
import { CategoryManagerModal } from './CategoryManagerModal';
import { WorkspaceFormModal } from './WorkspaceFormModal';

export function WorkspacePage() {
  const { slug } = useParams<{ slug: string }>();
  const navigate = useNavigate();
  const { refreshPlatform, openAddTracker } = usePlatform();

  const [workspace, setWorkspace] = useState<WorkspaceRead | null>(null);
  const [categories, setCategories] = useState<CategoryRead[]>([]);
  const [trackers, setTrackers] = useState<TrackerRead[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ message: string; requestId: string | null } | null>(null);
  const [editOpen, setEditOpen] = useState(false);
  const [catOpen, setCatOpen] = useState(false);
  const [quickLogTracker, setQuickLogTracker] = useState<TrackerRead | null>(null);

  const loadWorkspace = useCallback(async () => {
    if (!slug) return;
    setLoading(true);
    setError(null);
    try {
      const allWs = await apiClient.listWorkspaces(true);
      const found = allWs.find((w) => w.slug === slug) ?? null;
      if (!found) {
        setWorkspace(null);
        setError({ message: `Workspace "${slug}" was not found.`, requestId: null });
        return;
      }
      setWorkspace(found);
      const [cats, trks] = await Promise.all([
        apiClient.listCategories(found.id, false),
        apiClient.listTrackers({ workspaceId: found.id, includeArchived: false }),
      ]);
      setCategories(cats);
      setTrackers(trks);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [slug]);

  useEffect(() => {
    if (!slug) return;
    let active = true;
    const run = async () => {
      try {
        const allWs = await apiClient.listWorkspaces(true);
        const found = allWs.find((w) => w.slug === slug) ?? null;
        if (!active) return;
        if (!found) {
          setWorkspace(null);
          setError({ message: `Workspace "${slug}" was not found.`, requestId: null });
          return;
        }
        setWorkspace(found);
        const [cats, trks] = await Promise.all([
          apiClient.listCategories(found.id, false),
          apiClient.listTrackers({ workspaceId: found.id, includeArchived: false }),
        ]);
        if (!active) return;
        setCategories(cats);
        setTrackers(trks);
        setError(null);
      } catch (err) {
        if (active) setError(extractErrorMessage(err));
      } finally {
        if (active) setLoading(false);
      }
    };
    void run();
    return () => {
      active = false;
    };
  }, [slug]);

  const handleArchiveWorkspace = async () => {
    if (!workspace) return;
    try {
      await apiClient.archiveWorkspace(workspace.id);
      await refreshPlatform();
      navigate('/trackers', { replace: true });
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleDeleteWorkspace = async () => {
    if (!workspace) return;
    setError(null);
    try {
      await apiClient.deleteWorkspace(workspace.id);
      await refreshPlatform();
      navigate('/', { replace: true });
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  if (loading) {
    return (
      <div className="flex flex-col gap-4">
        <Skeleton className="h-10 w-60" />
        <Skeleton className="h-36 w-full" />
      </div>
    );
  }

  if (!workspace) {
    return (
      <ErrorBanner
        title="Workspace unavailable"
        message={error?.message ?? 'Workspace not found.'}
        requestId={error?.requestId}
      />
    );
  }

  const uncategorized = trackers.filter((t) => !t.category_id);

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex items-center gap-3">
          <span
            className="flex h-10 w-10 items-center justify-center rounded-[var(--radius-md)] border border-white/10"
            style={{ backgroundColor: `${resolveColorHex(workspace.color_token)}22` }}
          >
            <span
              className="h-3 w-3 rounded-full"
              style={{ backgroundColor: resolveColorHex(workspace.color_token) }}
            />
          </span>
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-text-primary text-lg font-semibold">{workspace.name}</h2>
              <Badge tone="neutral">/w/{workspace.slug}</Badge>
            </div>
            {workspace.description && (
              <p className="text-text-secondary mt-0.5 text-xs">{workspace.description}</p>
            )}
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button variant="secondary" size="sm" onClick={() => setCatOpen(true)}>
            <FolderPlus className="h-3.5 w-3.5" aria-hidden="true" />
            Categories
          </Button>
          <Button variant="secondary" size="sm" onClick={() => setEditOpen(true)}>
            <Edit2 className="h-3.5 w-3.5" aria-hidden="true" />
            Edit
          </Button>
          <Button variant="secondary" size="sm" onClick={() => void handleArchiveWorkspace()}>
            <Archive className="h-3.5 w-3.5" aria-hidden="true" />
            Archive
          </Button>
          <Button variant="secondary" size="sm" onClick={() => void handleDeleteWorkspace()}>
            <Trash2 className="text-danger h-3.5 w-3.5" aria-hidden="true" />
            Delete
          </Button>
          <Button variant="primary" size="sm" onClick={openAddTracker}>
            <Plus className="h-3.5 w-3.5" aria-hidden="true" />
            Add Tracker
          </Button>
        </div>
      </div>

      {error && (
        <ErrorBanner title="Workspace notice" message={error.message} requestId={error.requestId} />
      )}

      {trackers.length === 0 ? (
        <EmptyState
          title="No trackers in this workspace yet"
          description="Create a custom tracker or install a starter template into this workspace."
          action={
            <div className="flex gap-2">
              <Button variant="primary" size="sm" onClick={openAddTracker}>
                Add Tracker
              </Button>
              <Link
                to="/trackers?tab=templates"
                className="bg-surface border-border-default text-text-primary hover:bg-surface-hover inline-flex h-8 items-center rounded-[var(--radius-sm)] border px-3 text-xs font-medium"
              >
                From Template
              </Link>
            </div>
          }
        />
      ) : (
        <div className="flex flex-col gap-5">
          {categories.map((cat) => {
            const catTrackers = trackers.filter((t) => t.category_id === cat.id);
            if (catTrackers.length === 0) return null;
            return (
              <section key={cat.id} className="flex flex-col gap-2.5">
                <h3 className="text-text-secondary text-xs font-semibold tracking-wider uppercase">
                  {cat.name}
                </h3>
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
                  {catTrackers.map((t) => (
                    <Card key={t.id} className="flex items-center justify-between gap-3 p-4">
                      <div className="min-w-0">
                        <Link
                          to={`/trackers/${t.id}`}
                          className="text-text-primary hover:text-accent-hover block truncate text-sm font-medium"
                        >
                          {t.name}
                        </Link>
                        <p className="text-text-muted text-[11px]">
                          {t.tracking_mode === 'yes_no' ? 'Yes/No' : 'Manual'} ·{' '}
                          <span className="metric-value">{t.entry_count}</span> entries
                        </p>
                      </div>
                      <Button variant="secondary" size="sm" onClick={() => setQuickLogTracker(t)}>
                        Log
                      </Button>
                    </Card>
                  ))}
                </div>
              </section>
            );
          })}

          {uncategorized.length > 0 && (
            <section className="flex flex-col gap-2.5">
              {categories.length > 0 && (
                <h3 className="text-text-secondary text-xs font-semibold tracking-wider uppercase">
                  Uncategorized
                </h3>
              )}
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {uncategorized.map((t) => (
                  <Card key={t.id} className="flex items-center justify-between gap-3 p-4">
                    <div className="min-w-0">
                      <Link
                        to={`/trackers/${t.id}`}
                        className="text-text-primary hover:text-accent-hover block truncate text-sm font-medium"
                      >
                        {t.name}
                      </Link>
                      <p className="text-text-muted text-[11px]">
                        {t.tracking_mode === 'yes_no' ? 'Yes/No' : 'Manual'} ·{' '}
                        <span className="metric-value">{t.entry_count}</span> entries
                      </p>
                    </div>
                    <Button variant="secondary" size="sm" onClick={() => setQuickLogTracker(t)}>
                      Log
                    </Button>
                  </Card>
                ))}
              </div>
            </section>
          )}
        </div>
      )}

      <WorkspaceFormModal
        isOpen={editOpen}
        workspace={workspace}
        onClose={() => setEditOpen(false)}
        onSaved={(updated) => {
          setEditOpen(false);
          void refreshPlatform();
          if (updated.slug !== slug) {
            navigate(`/w/${updated.slug}`, { replace: true });
          } else {
            void loadWorkspace();
          }
        }}
      />

      <CategoryManagerModal
        isOpen={catOpen}
        workspaceId={workspace.id}
        categories={categories}
        onClose={() => setCatOpen(false)}
        onChanged={() => void loadWorkspace()}
      />

      {quickLogTracker && (
        <QuickLogEntryModal
          isOpen={true}
          tracker={quickLogTracker}
          defaultDate={new Date().toISOString().slice(0, 10)}
          onClose={() => setQuickLogTracker(null)}
          onSaved={() => {
            setQuickLogTracker(null);
            void loadWorkspace();
          }}
        />
      )}
    </div>
  );
}
