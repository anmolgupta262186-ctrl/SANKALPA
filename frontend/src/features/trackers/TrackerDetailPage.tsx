import { useCallback, useEffect, useState } from 'react';
import { useNavigate, useParams, useSearchParams } from 'react-router';
import { Archive, BookmarkPlus, Plus, RotateCcw, Trash2 } from 'lucide-react';
import { usePlatform } from '../../app/providers/PlatformProvider';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Input } from '../../components/ui/Input';
import { Skeleton } from '../../components/ui/Skeleton';
import { apiClient } from '../../lib/apiClient';
import { extractErrorMessage } from '../../lib/errors';
import { resolveColorHex, type TrackerEntryRead, type TrackerRead } from '../../lib/platformTypes';
import { DeleteTrackerConfirmModal } from './DeleteTrackerConfirmModal';
import { FieldBuilderModal } from './FieldBuilderModal';
import { PrivateTrackerCalendarView } from './PrivateTrackerCalendarView';
import { QuickLogEntryModal } from './QuickLogEntryModal';
import { RatingRuleEditor } from './RatingRuleEditor';
import { StatusConfigEditor } from './StatusConfigEditor';
import { TrackerAggregationSummary } from './TrackerAggregationSummary';
import { TrackerEntriesList } from './TrackerEntriesList';

type DetailTab = 'history' | 'calendar' | 'fields' | 'statuses' | 'rating' | 'scoring';

export function TrackerDetailPage() {
  const { id } = useParams<{ id: string }>();
  const [searchParams, setSearchParams] = useSearchParams();
  const navigate = useNavigate();
  const { refreshPlatform } = usePlatform();

  const [tracker, setTracker] = useState<TrackerRead | null>(null);
  const [entries, setEntries] = useState<TrackerEntryRead[]>([]);
  const [tab, setTab] = useState<DetailTab>(
    (searchParams.get('tab') as DetailTab | null) ?? 'history',
  );
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<{ message: string; requestId: string | null } | null>(null);

  const [quickLogOpen, setQuickLogOpen] = useState(false);
  const [fieldModalOpen, setFieldModalOpen] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [deleting, setDeleting] = useState(false);

  // Draft rating & scoring state
  const [ratingEnabled, setRatingEnabled] = useState(false);
  const [ratingConfig, setRatingConfig] = useState<Record<string, unknown> | null>(null);
  const [scoringEnabled, setScoringEnabled] = useState(false);
  const [scoringWeight, setScoringWeight] = useState('10.00');
  const [confirmPrivateScoring, setConfirmPrivateScoring] = useState(false);

  const loadAll = useCallback(async () => {
    if (!id) return;
    setLoading(true);
    setError(null);
    try {
      const [trk, ent] = await Promise.all([
        apiClient.getTracker(id),
        apiClient.listEntries(id, { limit: 100 }),
      ]);
      setTracker(trk);
      setEntries(ent.items);
      setRatingEnabled(trk.rating_enabled);
      setRatingConfig(trk.rating_config_json);
      setScoringEnabled(trk.scoring_enabled);
      setScoringWeight(trk.scoring_weight);
      setRefreshKey((k) => k + 1);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    if (!id) return;
    let active = true;
    Promise.all([apiClient.getTracker(id), apiClient.listEntries(id, { limit: 100 })])
      .then(([trk, ent]) => {
        if (!active) return;
        setTracker(trk);
        setEntries(ent.items);
        setRatingEnabled(trk.rating_enabled);
        setRatingConfig(trk.rating_config_json);
        setScoringEnabled(trk.scoring_enabled);
        setScoringWeight(trk.scoring_weight);
        setError(null);
      })
      .catch((err) => {
        if (active) setError(extractErrorMessage(err));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [id]);

  const switchTab = (next: DetailTab) => {
    setTab(next);
    setSearchParams(next === 'history' ? {} : { tab: next }, { replace: true });
  };

  const handleSaveStatusConfig = async (next: Record<string, unknown>) => {
    if (!tracker) return;
    setSaving(true);
    setError(null);
    setNotice(null);
    try {
      await apiClient.updateTracker(tracker.id, {
        version: tracker.version,
        status_config_json: next,
      });
      setNotice('Status configuration saved.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleSaveRating = async () => {
    if (!tracker) return;
    setSaving(true);
    setError(null);
    setNotice(null);
    try {
      await apiClient.updateTracker(tracker.id, {
        version: tracker.version,
        rating_enabled: ratingEnabled,
        rating_config_json: ratingConfig,
      });
      setNotice('Rating rule saved.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleSaveScoring = async () => {
    if (!tracker) return;
    setSaving(true);
    setError(null);
    setNotice(null);
    try {
      await apiClient.updateTracker(tracker.id, {
        version: tracker.version,
        scoring_enabled: scoringEnabled,
        scoring_weight: scoringWeight,
        confirm_private_scoring: confirmPrivateScoring,
      });
      setNotice('Scoring preference saved (applies when M4 live scoring activates).');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleSaveTemplate = async () => {
    if (!tracker) return;
    setError(null);
    setNotice(null);
    try {
      await apiClient.saveAsTemplate({
        tracker_id: tracker.id,
        name: `${tracker.name} Template`,
        description: tracker.description,
        icon: tracker.icon,
      });
      setNotice('Saved as reusable template (zero personal entries copied).');
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleArchiveToggle = async () => {
    if (!tracker) return;
    if (tracker.is_archived) {
      await apiClient.restoreTracker(tracker.id);
    } else {
      await apiClient.archiveTracker(tracker.id);
    }
    await refreshPlatform();
    await loadAll();
  };

  const handleConfirmDelete = async () => {
    if (!tracker) return;
    setDeleting(true);
    try {
      await apiClient.deleteTracker(tracker.id);
      setDeleteOpen(false);
      await refreshPlatform();
      navigate('/trackers', { replace: true });
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setDeleting(false);
    }
  };

  if (loading && !tracker) {
    return (
      <div className="flex flex-col gap-4">
        <Skeleton className="h-10 w-64" />
        <Skeleton className="h-48 w-full" />
      </div>
    );
  }

  if (!tracker) {
    return (
      <ErrorBanner
        title="Tracker unavailable"
        message={error?.message ?? 'Tracker not found.'}
        requestId={error?.requestId}
      />
    );
  }

  const tabs: { key: DetailTab; label: string }[] = [
    { key: 'history', label: 'History & Aggregations' },
    { key: 'calendar', label: 'Calendar' },
    { key: 'fields', label: 'Fields' },
    { key: 'statuses', label: 'Statuses' },
    { key: 'rating', label: 'Rating' },
    { key: 'scoring', label: 'Scoring (M4)' },
  ];

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex items-center gap-3">
          <span
            className="h-3.5 w-3.5 shrink-0 rounded-full"
            style={{ backgroundColor: resolveColorHex(tracker.color_token) }}
          />
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="text-text-primary text-lg font-semibold">{tracker.name}</h2>
              {tracker.visibility === 'private' && <Badge tone="steady">Private</Badge>}
              {tracker.is_archived && <Badge tone="neutral">Archived</Badge>}
              <Badge tone="accent">
                {tracker.tracking_mode === 'yes_no' ? 'Yes/No' : 'Manual Input'}
              </Badge>
            </div>
            {tracker.description && (
              <p className="text-text-secondary mt-0.5 text-xs">{tracker.description}</p>
            )}
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {!tracker.is_archived && (
            <Button variant="primary" size="sm" onClick={() => setQuickLogOpen(true)}>
              <Plus className="h-3.5 w-3.5" aria-hidden="true" />
              Log Entry
            </Button>
          )}
          <Button variant="secondary" size="sm" onClick={() => void handleSaveTemplate()}>
            <BookmarkPlus className="h-3.5 w-3.5" aria-hidden="true" />
            Save as Template
          </Button>
          <Button variant="secondary" size="sm" onClick={() => void handleArchiveToggle()}>
            {tracker.is_archived ? (
              <>
                <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
                Restore
              </>
            ) : (
              <>
                <Archive className="h-3.5 w-3.5" aria-hidden="true" />
                Archive
              </>
            )}
          </Button>
          <Button variant="ghost" size="sm" onClick={() => setDeleteOpen(true)}>
            <Trash2 className="text-danger h-3.5 w-3.5" aria-hidden="true" />
            Delete
          </Button>
        </div>
      </div>

      {notice && (
        <div
          role="status"
          className="bg-success/10 border-success/30 text-success rounded-[var(--radius-sm)] border px-3 py-2 text-xs"
        >
          {notice}
        </div>
      )}
      {error && (
        <ErrorBanner title="Action failed" message={error.message} requestId={error.requestId} />
      )}

      <div
        role="tablist"
        aria-label="Tracker tabs"
        className="border-border-subtle flex flex-wrap gap-1 border-b"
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
            {item.label}
          </button>
        ))}
      </div>

      {tab === 'history' && (
        <div className="flex flex-col gap-5">
          <TrackerAggregationSummary tracker={tracker} refreshKey={refreshKey} />
          <Card className="flex flex-col gap-3 p-4">
            <h3 className="text-text-primary text-sm font-semibold">Entries</h3>
            <TrackerEntriesList
              tracker={tracker}
              entries={entries}
              onChanged={() => void loadAll()}
            />
          </Card>
        </div>
      )}

      {tab === 'calendar' && (
        <PrivateTrackerCalendarView
          trackerId={tracker.id}
          isPrivate={tracker.visibility === 'private'}
        />
      )}

      {tab === 'fields' && (
        <Card className="flex flex-col gap-4 p-4">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-text-primary text-sm font-semibold">Schema Fields</h3>
              <p className="text-text-muted text-[11px]">
                Archiving a field hides it from new entries while preserving historical data.
              </p>
            </div>
            <Button variant="primary" size="sm" onClick={() => setFieldModalOpen(true)}>
              <Plus className="h-3.5 w-3.5" aria-hidden="true" />
              Add Field
            </Button>
          </div>
          <ul className="divide-border-subtle divide-y">
            {tracker.fields.map((f) => (
              <li key={f.id} className="flex items-center justify-between gap-2 py-2.5 text-xs">
                <div>
                  <p className="text-text-primary font-medium">
                    {f.label} <span className="font-mono text-text-muted">({f.field_key})</span>
                  </p>
                  <p className="text-text-muted text-[11px]">
                    {f.field_type}
                    {f.unit ? ` · ${f.unit}` : ''} · {f.aggregation_mode.toUpperCase()}
                    {f.is_primary_metric ? ' · primary' : ''}
                    {f.is_required ? ' · required' : ''}
                    {f.is_archived ? ' · archived' : ''}
                  </p>
                </div>
                {!f.is_archived &&
                  !(tracker.tracking_mode === 'yes_no' && f.field_key === 'achieved') && (
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => {
                        void apiClient.archiveTrackerField(tracker.id, f.id).then(() => loadAll());
                      }}
                    >
                      Archive
                    </Button>
                  )}
              </li>
            ))}
          </ul>
        </Card>
      )}

      {tab === 'statuses' && (
        <StatusConfigEditor
          value={tracker.status_config_json}
          saving={saving}
          onSave={(next) => void handleSaveStatusConfig(next)}
        />
      )}

      {tab === 'rating' && (
        <RatingRuleEditor
          trackingMode={tracker.tracking_mode}
          fields={tracker.fields}
          enabled={ratingEnabled}
          config={ratingConfig}
          saving={saving}
          onChange={(en, cfg) => {
            setRatingEnabled(en);
            setRatingConfig(cfg);
          }}
          onSave={() => void handleSaveRating()}
        />
      )}

      {tab === 'scoring' && (
        <Card className="flex flex-col gap-4 p-4">
          <div>
            <h3 className="text-text-primary text-sm font-semibold">
              Overall Daily Score Participation (M4)
            </h3>
            <p className="text-text-muted text-[11px]">
              Optional opt-in per ARD-05. Live Daily Performance Score v2.0.0 activates in Milestone
              M4.
            </p>
          </div>
          <label className="bg-surface-elevated border-border-subtle flex items-center justify-between rounded-[var(--radius-sm)] border p-3 text-xs text-text-primary">
            <span>Include this tracker in Overall Daily Performance Score</span>
            <input
              type="checkbox"
              checked={scoringEnabled}
              onChange={(e) => setScoringEnabled(e.target.checked)}
              className="accent-accent h-4 w-4"
            />
          </label>
          <div className="max-w-xs">
            <Input
              label="Relative weight"
              className="metric-value"
              value={scoringWeight}
              onChange={(e) => setScoringWeight(e.target.value)}
            />
          </div>
          {tracker.visibility === 'private' && scoringEnabled && (
            <label className="bg-score-steady/10 border-score-steady/30 flex items-start gap-2 rounded-[var(--radius-sm)] border p-3 text-xs text-text-secondary">
              <input
                type="checkbox"
                checked={confirmPrivateScoring}
                onChange={(e) => setConfirmPrivateScoring(e.target.checked)}
                className="accent-accent mt-0.5 h-4 w-4"
              />
              <span>Confirm enabling scoring on this private tracker.</span>
            </label>
          )}
          <div className="flex justify-end">
            <Button
              variant="primary"
              size="sm"
              isLoading={saving}
              onClick={() => void handleSaveScoring()}
            >
              Save Scoring Preference
            </Button>
          </div>
        </Card>
      )}

      <QuickLogEntryModal
        isOpen={quickLogOpen}
        tracker={tracker}
        defaultDate={new Date().toISOString().slice(0, 10)}
        onClose={() => setQuickLogOpen(false)}
        onSaved={() => {
          setQuickLogOpen(false);
          void loadAll();
        }}
      />

      <FieldBuilderModal
        isOpen={fieldModalOpen}
        trackerId={tracker.id}
        onClose={() => setFieldModalOpen(false)}
        onSaved={() => {
          setFieldModalOpen(false);
          void loadAll();
        }}
      />

      <DeleteTrackerConfirmModal
        isOpen={deleteOpen}
        tracker={tracker}
        deleting={deleting}
        onClose={() => setDeleteOpen(false)}
        onArchiveInstead={() => {
          setDeleteOpen(false);
          void handleArchiveToggle();
        }}
        onConfirmDelete={() => void handleConfirmDelete()}
      />
    </div>
  );
}
