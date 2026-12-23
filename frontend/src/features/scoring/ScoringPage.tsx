import { useCallback, useEffect, useState } from 'react';
import { useSearchParams } from 'react-router';
import { ChevronLeft, ChevronRight, RefreshCw } from 'lucide-react';
import { usePlatform } from '../../app/providers/PlatformProvider';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Input } from '../../components/ui/Input';
import { Select } from '../../components/ui/Select';
import { Skeleton } from '../../components/ui/Skeleton';
import { apiClient, type MissingPolicy } from '../../lib/apiClient';
import { extractErrorMessage } from '../../lib/errors';
import { formatUtcTimestamp, getLocalTodayIso, shiftIsoDate } from '../../lib/format';
import type {
  DailyScoreRead,
  FormulaVersionRead,
  RecalculateResponse,
  TrackerRead,
} from '../../lib/platformTypes';
import { ScoreBreakdownCard } from './ScoreBreakdownCard';
import { TrackerScoringConfigEditor } from './TrackerScoringConfigEditor';

type ScoringTab = 'breakdown' | 'rules' | 'formulas';

export function ScoringPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const { userTimezone, standardTrackers, refreshPlatform } = usePlatform();
  const todayIso = getLocalTodayIso(userTimezone);

  const initialTab = (searchParams.get('tab') as ScoringTab | null) ?? 'breakdown';
  const [tab, setTab] = useState<ScoringTab>(
    initialTab === 'rules' || initialTab === 'formulas' ? initialTab : 'breakdown',
  );
  const [dateStr, setDateStr] = useState(todayIso);
  const [dailyScore, setDailyScore] = useState<DailyScoreRead | null>(null);
  const [formulas, setFormulas] = useState<FormulaVersionRead[]>([]);
  const [selectedTrackerId, setSelectedTrackerId] = useState<string>('');

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<{ message: string; requestId: string | null } | null>(null);

  // Create formula version draft
  const [newVersion, setNewVersion] = useState('v2.1.0');
  const [newName, setNewName] = useState('');
  const [newDesc, setNewDesc] = useState('');
  const [newPolicy, setNewPolicy] = useState<MissingPolicy>('normalize_active');
  const [newMinCov, setNewMinCov] = useState('50.00');
  const [activateNew, setActivateNew] = useState(false);

  // Explicit recalculation draft
  const [recalcFrom, setRecalcFrom] = useState(todayIso);
  const [recalcTo, setRecalcTo] = useState(todayIso);
  const [recalcVersion, setRecalcVersion] = useState('');
  const [recalcResult, setRecalcResult] = useState<RecalculateResponse | null>(null);

  const loadScore = useCallback(async (targetDate: string) => {
    setLoading(true);
    setError(null);
    try {
      const [sc, fms] = await Promise.all([
        apiClient.getDailyScore(targetDate),
        apiClient.listFormulaVersions(),
      ]);
      setDailyScore(sc);
      setFormulas(fms);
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
        const [sc, fms] = await Promise.all([
          apiClient.getDailyScore(dateStr),
          apiClient.listFormulaVersions(),
        ]);
        if (!active) return;
        setDailyScore(sc);
        setFormulas(fms);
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
  }, [dateStr]);

  const effectiveTrackerId = selectedTrackerId || standardTrackers[0]?.id || '';

  const switchTab = (next: ScoringTab) => {
    setTab(next);
    setSearchParams(next === 'breakdown' ? {} : { tab: next }, { replace: true });
  };

  const handleActivateFormula = async (version: string) => {
    setBusy(true);
    setNotice(null);
    setError(null);
    try {
      await apiClient.activateFormulaVersion(version);
      setNotice(`Activated formula ${version} forward-only (historical scores unchanged).`);
      await loadScore(dateStr);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleCreateFormula = async () => {
    setBusy(true);
    setNotice(null);
    setError(null);
    try {
      await apiClient.createFormulaVersion({
        version: newVersion.trim(),
        name: newName.trim(),
        description: newDesc.trim(),
        rubric_definition_json: {
          missing_policy: newPolicy,
          min_coverage_pct: newMinCov.trim(),
          include_partial: true,
        },
        activate: activateNew,
      });
      setNotice(`Created immutable formula version ${newVersion.trim()}.`);
      setNewName('');
      setNewDesc('');
      await loadScore(dateStr);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleRecalculate = async () => {
    setBusy(true);
    setNotice(null);
    setError(null);
    setRecalcResult(null);
    try {
      const res = await apiClient.recalculateScores({
        from_date: recalcFrom,
        to_date: recalcTo,
        formula_version: recalcVersion || null,
      });
      setRecalcResult(res);
      setNotice(
        `Recalculated ${res.recalculated_dates} date(s) using ${res.formula_version} (${res.superseded_count} superseded, prior snapshots preserved).`,
      );
      await loadScore(dateStr);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const selectedTracker: TrackerRead | undefined = standardTrackers.find(
    (t) => t.id === effectiveTrackerId,
  );

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-text-primary text-lg font-semibold">Scoring Studio</h2>
          <p className="text-text-muted text-xs">
            Configurable v2.0.0 engine with exact Decimal math, missing-data neutrality, and
            immutable formula snapshots.
          </p>
        </div>
        <Button
          variant="secondary"
          size="sm"
          disabled={loading}
          onClick={() => void loadScore(dateStr)}
        >
          <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
          Refresh
        </Button>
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
        <ErrorBanner title="Scoring error" message={error.message} requestId={error.requestId} />
      )}

      <div
        role="tablist"
        aria-label="Scoring sections"
        className="border-border-subtle flex flex-wrap gap-1 border-b"
      >
        {(
          [
            { key: 'breakdown', label: 'Daily Breakdown' },
            { key: 'rules', label: 'Tracker Rules' },
            { key: 'formulas', label: 'Formulas & Recalculation' },
          ] as const
        ).map((item) => (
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

      {tab === 'breakdown' && (
        <div className="flex flex-col gap-4">
          <div className="flex flex-wrap items-center gap-2">
            <Button
              variant="secondary"
              size="sm"
              aria-label="Previous score day"
              onClick={() => setDateStr(shiftIsoDate(dateStr, -1))}
            >
              <ChevronLeft className="h-4 w-4" aria-hidden="true" />
            </Button>
            <Input
              aria-label="Score date"
              type="date"
              value={dateStr}
              onChange={(e) => e.target.value && setDateStr(e.target.value)}
              className="metric-value w-40"
            />
            <Button
              variant="secondary"
              size="sm"
              aria-label="Next score day"
              onClick={() => setDateStr(shiftIsoDate(dateStr, 1))}
            >
              <ChevronRight className="h-4 w-4" aria-hidden="true" />
            </Button>
            {dateStr !== todayIso && (
              <Button variant="ghost" size="sm" onClick={() => setDateStr(todayIso)}>
                Today
              </Button>
            )}
          </div>
          {loading || !dailyScore ? (
            <Skeleton className="h-64 w-full" />
          ) : (
            <ScoreBreakdownCard
              key={`${dailyScore.record_date}-${dailyScore.id ?? 'live'}`}
              score={dailyScore}
            />
          )}
        </div>
      )}

      {tab === 'rules' && (
        <div className="flex flex-col gap-4">
          {standardTrackers.length === 0 ? (
            <Card className="p-4 text-xs text-text-muted">
              Create a tracker first in Tracker Studio before configuring scoring rules.
            </Card>
          ) : (
            <>
              <div className="max-w-sm">
                <Select
                  label="Select Tracker"
                  value={effectiveTrackerId}
                  onChange={(e) => setSelectedTrackerId(e.target.value)}
                >
                  {standardTrackers.map((t) => (
                    <option key={t.id} value={t.id}>
                      {t.name} {t.scoring_enabled ? '(Opted In)' : '(Excluded)'}
                    </option>
                  ))}
                </Select>
              </div>
              {selectedTracker && (
                <TrackerScoringConfigEditor
                  key={`${selectedTracker.id}-${selectedTracker.version}`}
                  tracker={selectedTracker}
                  onSaved={() => {
                    void refreshPlatform();
                    void loadScore(dateStr);
                  }}
                />
              )}
            </>
          )}
        </div>
      )}

      {tab === 'formulas' && (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
          <Card className="flex flex-col gap-3 p-4 lg:col-span-7">
            <h3 className="text-text-primary text-sm font-semibold">
              Immutable Formula Version History
            </h3>
            <p className="text-text-muted text-[11px]">
              Formula v1.0.0 remains preserved untouched (ARD-05 #8). Activating a version applies
              forward-only without rewriting past daily scores.
            </p>
            <ul className="divide-border-subtle divide-y text-xs">
              {formulas.map((f) => (
                <li key={f.version} className="flex flex-col gap-1.5 py-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-text-primary text-sm font-semibold">
                        {f.version}
                      </span>
                      <span className="text-text-primary font-medium">{f.name}</span>
                      {f.is_active && <Badge tone="accent">Active</Badge>}
                      <Badge tone="neutral">{f.is_system ? 'System' : 'Custom'}</Badge>
                    </div>
                    {!f.is_active && (
                      <Button
                        variant="secondary"
                        size="sm"
                        disabled={busy}
                        onClick={() => void handleActivateFormula(f.version)}
                      >
                        Activate Forward-Only
                      </Button>
                    )}
                  </div>
                  <p className="text-text-secondary text-[11px]">{f.description}</p>
                  <p className="text-text-muted text-[10px]">
                    Released {formatUtcTimestamp(f.released_at_utc)}
                  </p>
                </li>
              ))}
            </ul>
          </Card>

          <div className="flex flex-col gap-4 lg:col-span-5">
            <Card className="flex flex-col gap-3 p-4">
              <h3 className="text-text-primary text-sm font-semibold">
                Create Custom Formula Version
              </h3>
              <Input
                label="Version (semver)"
                placeholder="v2.1.0"
                className="metric-value"
                value={newVersion}
                onChange={(e) => setNewVersion(e.target.value)}
              />
              <Input
                label="Name"
                placeholder="Strict 70% Coverage Formula"
                value={newName}
                onChange={(e) => setNewName(e.target.value)}
              />
              <Input
                label="Description"
                placeholder="Why this version was created..."
                value={newDesc}
                onChange={(e) => setNewDesc(e.target.value)}
              />
              <div className="grid grid-cols-2 gap-2">
                <Select
                  label="Missing Policy"
                  value={newPolicy}
                  onChange={(e) => setNewPolicy(e.target.value as MissingPolicy)}
                >
                  <option value="normalize_active">normalize_active</option>
                  <option value="neutral_baseline">neutral_baseline</option>
                  <option value="zero_unlogged">zero_unlogged</option>
                </Select>
                <Input
                  label="Min Coverage %"
                  className="metric-value"
                  value={newMinCov}
                  onChange={(e) => setNewMinCov(e.target.value)}
                />
              </div>
              <label className="flex items-center gap-2 text-xs text-text-secondary">
                <input
                  type="checkbox"
                  checked={activateNew}
                  onChange={(e) => setActivateNew(e.target.checked)}
                  className="accent-accent h-4 w-4"
                />
                <span>Activate forward-only immediately</span>
              </label>
              <Button
                variant="primary"
                size="sm"
                isLoading={busy}
                disabled={!newVersion.trim() || !newName.trim() || !newDesc.trim()}
                onClick={() => void handleCreateFormula()}
              >
                Create Version
              </Button>
            </Card>

            <Card className="flex flex-col gap-3 p-4">
              <h3 className="text-text-primary text-sm font-semibold">
                Explicit Safe Recalculation
              </h3>
              <p className="text-text-muted text-[11px]">
                Appends new immutable snapshots for the selected date range and marks prior rows as
                superseded (never deletes or mutates past snapshots).
              </p>
              <div className="grid grid-cols-2 gap-2">
                <Input
                  label="From Date"
                  type="date"
                  value={recalcFrom}
                  onChange={(e) => setRecalcFrom(e.target.value)}
                />
                <Input
                  label="To Date"
                  type="date"
                  value={recalcTo}
                  onChange={(e) => setRecalcTo(e.target.value)}
                />
              </div>
              <Select
                label="Formula Version"
                value={recalcVersion}
                onChange={(e) => setRecalcVersion(e.target.value)}
              >
                <option value="">Use active formula</option>
                {formulas.map((f) => (
                  <option key={f.version} value={f.version}>
                    {f.version} — {f.name}
                  </option>
                ))}
              </Select>
              <Button
                variant="secondary"
                size="sm"
                isLoading={busy}
                onClick={() => void handleRecalculate()}
              >
                Recalculate Range
              </Button>
              {recalcResult && (
                <p className="text-text-secondary text-[11px]">
                  Done: {recalcResult.created_count} snapshot(s) appended,{' '}
                  {recalcResult.superseded_count} superseded.
                </p>
              )}
            </Card>
          </div>
        </div>
      )}
    </div>
  );
}
