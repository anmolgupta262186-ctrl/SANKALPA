import { useState } from 'react';
import { Link } from 'react-router';
import { ChevronDown, ChevronRight, History } from 'lucide-react';
import { ScoreRing } from '../../components/ScoreRing';
import { Badge, type BadgeTone } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { apiClient } from '../../lib/apiClient';
import { formatUtcTimestamp } from '../../lib/format';
import type { DailyScoreRead, ScoringDataStatus } from '../../lib/platformTypes';

interface ScoreBreakdownCardProps {
  score: DailyScoreRead;
  compact?: boolean;
  showHistoryButton?: boolean;
}

function statusBadgeTone(st: ScoringDataStatus): BadgeTone {
  switch (st) {
    case 'logged':
      return 'elite';
    case 'partial':
      return 'steady';
    case 'rest_exempt':
      return 'neutral';
    case 'missing':
      return 'missing';
    case 'not_scheduled':
      return 'neutral';
  }
}

function statusLabel(st: ScoringDataStatus): string {
  switch (st) {
    case 'logged':
      return 'Logged';
    case 'partial':
      return 'Partial';
    case 'rest_exempt':
      return 'Rest / Exempt';
    case 'missing':
      return 'Unlogged';
    case 'not_scheduled':
      return 'Not Scheduled';
  }
}

export function ScoreBreakdownCard({
  score,
  compact = false,
  showHistoryButton = true,
}: ScoreBreakdownCardProps) {
  const [historyOpen, setHistoryOpen] = useState(false);
  const [historyRows, setHistoryRows] = useState<DailyScoreRead[] | null>(null);
  const [loadingHistory, setLoadingHistory] = useState(false);

  const hasScored = score.opted_in_trackers_count > 0 || score.scheduled_scored_count > 0;
  const numericScore = score.total_score !== null ? Number(score.total_score) : null;
  const covNum = Number(score.coverage_pct);
  const minCovNum = Number(score.min_coverage_pct_snapshot);

  const toggleHistory = async () => {
    if (historyOpen) {
      setHistoryOpen(false);
      return;
    }
    setHistoryOpen(true);
    if (historyRows === null) {
      setLoadingHistory(true);
      try {
        const rows = await apiClient.getDailyScoreHistory(score.record_date);
        setHistoryRows(rows);
      } finally {
        setLoadingHistory(false);
      }
    }
  };

  return (
    <Card className="flex flex-col gap-4 p-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h3 className="text-text-primary text-sm font-semibold">
            Daily Score Breakdown · <span className="metric-value">{score.record_date}</span>
          </h3>
          <p className="text-text-muted mt-0.5 text-[11px]">
            {score.persisted
              ? `Immutable snapshot saved ${score.computed_at_utc ? formatUtcTimestamp(score.computed_at_utc) : ''}`
              : 'Live preview (no persisted snapshot saved yet for this date).'}
          </p>
        </div>
        <div className="flex items-center gap-2">
          {showHistoryButton && score.persisted && (
            <Button variant="secondary" size="sm" onClick={() => void toggleHistory()}>
              <History className="h-3.5 w-3.5" aria-hidden="true" />
              {historyOpen ? 'Hide History' : 'Snapshot History'}
            </Button>
          )}
          <Link to="/scoring" className="text-accent-hover hover:text-text-primary text-xs">
            Scoring Studio
          </Link>
        </div>
      </div>

      <ScoreRing
        score={numericScore}
        loggedCount={score.active_trackers_count}
        totalCategories={Math.max(score.scheduled_scored_count, score.active_trackers_count, 1)}
        coveragePct={hasScored ? covNum : null}
        minCoveragePct={minCovNum}
        isValidDay={score.is_valid_day}
        formulaVersion={score.formula_version}
        partialCount={score.partial_count}
        hasScoredTrackers={hasScored}
        missingPolicy={score.missing_policy_used}
        compact={compact}
      />

      {hasScored && (
        <div className="grid grid-cols-2 gap-2 text-xs sm:grid-cols-4">
          <div className="bg-surface-elevated border-border-subtle rounded-[var(--radius-sm)] border p-2.5">
            <p className="text-text-muted text-[10px]">Coverage</p>
            <p className="metric-value text-text-primary mt-0.5 font-semibold">
              {score.coverage_pct}% / {score.min_coverage_pct_snapshot}%
            </p>
          </div>
          <div className="bg-surface-elevated border-border-subtle rounded-[var(--radius-sm)] border p-2.5">
            <p className="text-text-muted text-[10px]">Policy</p>
            <p className="text-text-primary mt-0.5 truncate text-[11px] font-medium">
              {score.missing_policy_used}
            </p>
          </div>
          <div className="bg-surface-elevated border-border-subtle rounded-[var(--radius-sm)] border p-2.5">
            <p className="text-text-muted text-[10px]">Consistency (14d)</p>
            <p className="metric-value text-text-primary mt-0.5 font-semibold">
              {score.consistency_index_14d !== null ? `${score.consistency_index_14d}%` : '—'}
            </p>
          </div>
          <div className="bg-surface-elevated border-border-subtle rounded-[var(--radius-sm)] border p-2.5">
            <p className="text-text-muted text-[10px]">Output Quality</p>
            <p className="metric-value text-text-primary mt-0.5 font-semibold">
              {score.output_quality_index !== null ? `${score.output_quality_index}%` : '—'}
            </p>
          </div>
        </div>
      )}

      {!hasScored ? (
        <p className="text-text-muted text-xs leading-relaxed">
          No trackers are opted into overall scoring yet. Tracking, calendars, and per-tracker
          ratings stay completely independent until you opt in via{' '}
          <Link to="/scoring?tab=rules" className="text-accent-hover underline">
            Scoring Rules
          </Link>
          .
        </p>
      ) : (
        <div className="border-border-subtle overflow-x-auto rounded-[var(--radius-sm)] border">
          <table className="w-full min-w-[460px] text-left text-xs">
            <thead className="bg-surface-elevated text-text-muted border-border-subtle border-b text-[11px]">
              <tr>
                <th className="px-3 py-2 font-medium">Tracker</th>
                <th className="px-3 py-2 font-medium">Status</th>
                <th className="px-3 py-2 font-medium">Rule</th>
                <th className="px-3 py-2 text-right font-medium">Weight</th>
                <th className="px-3 py-2 text-right font-medium">Score / 10</th>
              </tr>
            </thead>
            <tbody className="divide-border-subtle divide-y">
              {score.tracker_snapshots.map((snap, idx) => (
                <tr key={snap.id ?? `${snap.tracker_name_snapshot}-${idx}`}>
                  <td className="px-3 py-2">
                    <div className="font-medium text-text-primary">
                      {snap.tracker_id ? (
                        <Link
                          to={`/trackers/${snap.tracker_id}`}
                          className="hover:text-accent-hover"
                        >
                          {snap.tracker_name_snapshot}
                        </Link>
                      ) : (
                        <span>{snap.tracker_name_snapshot}</span>
                      )}
                    </div>
                    {typeof snap.inputs_snapshot_json.explanation === 'string' && (
                      <p className="text-text-muted mt-0.5 text-[11px]">
                        {snap.inputs_snapshot_json.explanation}
                      </p>
                    )}
                  </td>
                  <td className="px-3 py-2">
                    <Badge tone={statusBadgeTone(snap.data_status)}>
                      {statusLabel(snap.data_status)}
                    </Badge>
                  </td>
                  <td className="font-mono text-text-secondary px-3 py-2 text-[11px]">
                    {snap.rule_type_snapshot}
                  </td>
                  <td className="metric-value text-text-secondary px-3 py-2 text-right">
                    {snap.weight_snapshot}
                  </td>
                  <td className="metric-value text-text-primary px-3 py-2 text-right font-semibold">
                    {snap.score !== null ? snap.score : '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {!compact && score.workspace_summaries.length > 0 && (
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          <div>
            <p className="text-text-muted mb-1.5 text-[11px] font-medium uppercase">By Workspace</p>
            <ul className="divide-border-subtle border-border-subtle divide-y rounded-[var(--radius-sm)] border text-xs">
              {score.workspace_summaries.map((g) => (
                <li
                  key={g.group_id ?? g.group_name}
                  className="flex items-center justify-between px-3 py-2"
                >
                  <span className="text-text-primary font-medium">{g.group_name}</span>
                  <span className="metric-value text-text-secondary">
                    {g.score !== null ? `${g.score}` : '—'} ({g.coverage_pct}% cov)
                  </span>
                </li>
              ))}
            </ul>
          </div>
          {score.category_summaries.length > 0 && (
            <div>
              <p className="text-text-muted mb-1.5 text-[11px] font-medium uppercase">
                By Category
              </p>
              <ul className="divide-border-subtle border-border-subtle divide-y rounded-[var(--radius-sm)] border text-xs">
                {score.category_summaries.map((g) => (
                  <li
                    key={g.group_id ?? g.group_name}
                    className="flex items-center justify-between px-3 py-2"
                  >
                    <span className="text-text-primary font-medium">{g.group_name}</span>
                    <span className="metric-value text-text-secondary">
                      {g.score !== null ? `${g.score}` : '—'} ({g.coverage_pct}% cov)
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {historyOpen && (
        <div className="border-border-subtle bg-surface-elevated rounded-[var(--radius-sm)] border p-3 text-xs">
          <div className="mb-2 flex items-center gap-1.5 font-semibold text-text-primary">
            {historyOpen ? (
              <ChevronDown className="h-3.5 w-3.5" aria-hidden="true" />
            ) : (
              <ChevronRight className="h-3.5 w-3.5" aria-hidden="true" />
            )}
            Immutable Calculation History
          </div>
          {loadingHistory ? (
            <p className="text-text-muted">Loading snapshot history...</p>
          ) : historyRows && historyRows.length > 0 ? (
            <ul className="divide-border-subtle divide-y">
              {historyRows.map((h) => (
                <li key={h.id} className="flex flex-wrap items-center justify-between gap-2 py-2">
                  <div className="flex items-center gap-2">
                    <Badge tone={h.is_current ? 'accent' : 'neutral'}>
                      {h.is_current ? 'Current' : 'Superseded'}
                    </Badge>
                    <span className="font-mono text-text-secondary">{h.formula_version}</span>
                    <span className="text-text-muted text-[11px]">
                      {h.computed_at_utc ? formatUtcTimestamp(h.computed_at_utc) : ''}
                    </span>
                  </div>
                  <span className="metric-value text-text-primary font-semibold">
                    {h.total_score !== null ? `${h.total_score} / 100` : 'Insufficient data'} (
                    {h.coverage_pct}%)
                  </span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-text-muted">No historical snapshots found.</p>
          )}
        </div>
      )}
    </Card>
  );
}
