import { useEffect, useState } from 'react';
import { AlertTriangle } from 'lucide-react';
import { Card } from '../../components/ui/Card';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Input } from '../../components/ui/Input';
import { Select } from '../../components/ui/Select';
import { Skeleton } from '../../components/ui/Skeleton';
import { apiClient } from '../../lib/apiClient';
import { extractErrorMessage } from '../../lib/errors';
import { formatRateAsPercent } from '../../lib/format';
import type {
  AggregationPeriod,
  FieldAggregationStat,
  TrackerAggregationsResponse,
  TrackerRead,
} from '../../lib/platformTypes';

interface TrackerAggregationSummaryProps {
  tracker: TrackerRead;
  refreshKey?: number;
}

const NUMERIC_TYPES = new Set(['number', 'duration', 'currency', 'rating']);
const GROUPABLE_TYPES = new Set(['select', 'multi_select', 'boolean', 'rating', 'text']);

function defaultRange(): { from: string; to: string } {
  const to = new Date();
  const from = new Date(to);
  from.setDate(to.getDate() - 13);
  return {
    from: from.toISOString().slice(0, 10),
    to: to.toISOString().slice(0, 10),
  };
}

function formatStatValue(stat: FieldAggregationStat): string {
  if (!stat.has_entries) return '—';
  if (stat.value === null || stat.value === undefined) return '—';
  const unit = stat.unit_snapshot ? ` ${stat.unit_snapshot}` : '';
  return `${String(stat.value)}${unit}`;
}

export function TrackerAggregationSummary({
  tracker,
  refreshKey = 0,
}: TrackerAggregationSummaryProps) {
  const init = defaultRange();
  const [period, setPeriod] = useState<AggregationPeriod>('daily');
  const [fromDate, setFromDate] = useState(init.from);
  const [toDate, setToDate] = useState(init.to);
  const [selectedField, setSelectedField] = useState<string>('');
  const [aggMode, setAggMode] = useState<string>('');
  const [groupBy, setGroupBy] = useState<string>('');
  const [data, setData] = useState<TrackerAggregationsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ message: string; requestId: string | null } | null>(null);

  const activeFields = tracker.fields.filter((f) => !f.is_archived);
  const groupableFields = activeFields.filter((f) => GROUPABLE_TYPES.has(f.field_type));
  const currentFieldObj =
    activeFields.find((f) => f.field_key === selectedField) ?? activeFields[0];
  const isNumericField = currentFieldObj ? NUMERIC_TYPES.has(currentFieldObj.field_type) : false;

  useEffect(() => {
    let active = true;
    apiClient
      .getTrackerAggregations(tracker.id, {
        period,
        from: fromDate,
        to: toDate,
        fields: selectedField || undefined,
        aggregation: aggMode || undefined,
        groupByFieldKey: groupBy || undefined,
      })
      .then((res) => {
        if (!active) return;
        setData(res);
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
  }, [tracker.id, period, fromDate, toDate, selectedField, aggMode, groupBy, refreshKey]);

  return (
    <Card className="flex flex-col gap-4 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-text-primary text-sm font-semibold">Aggregation Summary</h3>
          <p className="text-text-muted text-[11px]">
            Exact Decimal rollups independent of ratings and overall daily scores (ARD-15).
          </p>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-6">
        <Select
          label="Period"
          value={period}
          onChange={(e) => setPeriod(e.target.value as AggregationPeriod)}
        >
          <option value="daily">Daily</option>
          <option value="weekly">Weekly</option>
          <option value="monthly">Monthly</option>
          <option value="custom">Custom</option>
        </Select>
        <Input
          label="From"
          type="date"
          className="metric-value"
          value={fromDate}
          onChange={(e) => setFromDate(e.target.value)}
        />
        <Input
          label="To"
          type="date"
          className="metric-value"
          value={toDate}
          onChange={(e) => setToDate(e.target.value)}
        />
        <Select
          label="Field"
          value={selectedField}
          onChange={(e) => {
            setSelectedField(e.target.value);
            setAggMode('');
          }}
        >
          <option value="">All active fields</option>
          {activeFields.map((f) => (
            <option key={f.id} value={f.field_key}>
              {f.label}
            </option>
          ))}
        </Select>
        <Select label="Metric" value={aggMode} onChange={(e) => setAggMode(e.target.value)}>
          <option value="">Field default</option>
          {isNumericField && (
            <>
              <option value="sum">SUM</option>
              <option value="avg">AVG</option>
              <option value="min">MIN</option>
              <option value="max">MAX</option>
            </>
          )}
          <option value="count">COUNT</option>
          <option value="latest">LATEST</option>
        </Select>
        <Select label="Group by" value={groupBy} onChange={(e) => setGroupBy(e.target.value)}>
          <option value="">None</option>
          {groupableFields.map((f) => (
            <option key={f.id} value={f.field_key}>
              {f.label}
            </option>
          ))}
        </Select>
      </div>

      {error && (
        <ErrorBanner
          title="Aggregation error"
          message={error.message}
          requestId={error.requestId}
        />
      )}

      {loading ? (
        <Skeleton className="h-24 w-full" />
      ) : data ? (
        <div className="flex flex-col gap-4">
          {/* Totals strip */}
          <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
            <div className="bg-surface-elevated border-border-subtle rounded-[var(--radius-sm)] border p-3">
              <p className="text-text-muted text-[11px]">Logged Entries</p>
              <p className="metric-value text-text-primary mt-0.5 text-base font-semibold">
                {data.totals.entry_count}
              </p>
            </div>
            {data.totals.yes_no_summary && (
              <>
                <div className="bg-surface-elevated border-border-subtle rounded-[var(--radius-sm)] border p-3">
                  <p className="text-text-muted text-[11px]">Achieved</p>
                  <p className="metric-value text-status-complete mt-0.5 text-base font-semibold">
                    {data.totals.yes_no_summary.achieved_count} / {data.totals.yes_no_summary.count}
                  </p>
                </div>
                <div className="bg-surface-elevated border-border-subtle rounded-[var(--radius-sm)] border p-3">
                  <p className="text-text-muted text-[11px]">Achievement Rate</p>
                  <p className="metric-value text-text-primary mt-0.5 text-base font-semibold">
                    {formatRateAsPercent(data.totals.yes_no_summary.achievement_rate)}
                  </p>
                </div>
              </>
            )}
            {Object.values(data.totals.fields).map((stat) => (
              <div
                key={stat.field_key}
                className="bg-surface-elevated border-border-subtle rounded-[var(--radius-sm)] border p-3"
              >
                <p className="text-text-muted text-[11px]">
                  {stat.field_key} ({stat.mode.toUpperCase()})
                </p>
                <p className="metric-value text-text-primary mt-0.5 text-base font-semibold">
                  {formatStatValue(stat)}
                </p>
              </div>
            ))}
          </div>

          {/* Overlap warning for non-disjoint multi_select grouping (Q11) */}
          {!data.is_disjoint_partition && data.overlap_notice && (
            <div
              role="note"
              className="bg-score-steady/10 border-score-steady/30 flex items-start gap-2 rounded-[var(--radius-sm)] border p-3 text-xs leading-relaxed"
            >
              <AlertTriangle className="text-score-steady mt-0.5 h-4 w-4 shrink-0" />
              <p className="text-text-secondary">{data.overlap_notice}</p>
            </div>
          )}

          {/* Group breakdown */}
          {data.groups && (
            <div className="border-border-subtle overflow-x-auto rounded-[var(--radius-sm)] border">
              <table className="w-full text-left text-xs">
                <thead className="bg-surface-elevated text-text-muted border-border-subtle border-b">
                  <tr>
                    <th className="px-3 py-2 font-medium">Group</th>
                    <th className="px-3 py-2 font-medium">Entries</th>
                    {data.is_disjoint_partition && <th className="px-3 py-2 font-medium">Share</th>}
                    <th className="px-3 py-2 font-medium">Summary</th>
                  </tr>
                </thead>
                <tbody className="divide-border-subtle divide-y">
                  {data.groups.length === 0 ? (
                    <tr>
                      <td colSpan={4} className="text-text-muted px-3 py-4 text-center">
                        No grouped entries in this range.
                      </td>
                    </tr>
                  ) : (
                    data.groups.map((grp) => (
                      <tr key={grp.group_key ?? '__uncategorized'}>
                        <td className="text-text-primary px-3 py-2 font-medium">{grp.label}</td>
                        <td className="metric-value text-text-secondary px-3 py-2">
                          {grp.entry_count}
                        </td>
                        {data.is_disjoint_partition && (
                          <td className="metric-value text-text-secondary px-3 py-2">
                            {grp.share_pct !== null ? `${grp.share_pct}%` : '—'}
                          </td>
                        )}
                        <td className="metric-value text-text-primary px-3 py-2">
                          {Object.values(grp.fields)
                            .map((s) => `${s.field_key}: ${formatStatValue(s)}`)
                            .join(' · ') || '—'}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          )}

          {/* Period buckets */}
          <div className="border-border-subtle max-h-64 overflow-auto rounded-[var(--radius-sm)] border">
            <table className="w-full text-left text-xs">
              <thead className="bg-surface-elevated text-text-muted border-border-subtle sticky top-0 border-b">
                <tr>
                  <th className="px-3 py-2 font-medium">Period</th>
                  <th className="px-3 py-2 font-medium">Entries</th>
                  <th className="px-3 py-2 font-medium">Values</th>
                </tr>
              </thead>
              <tbody className="divide-border-subtle divide-y">
                {data.buckets.map((bucket) => (
                  <tr key={bucket.period_key}>
                    <td className="metric-value text-text-primary px-3 py-2">
                      {bucket.period_key}
                    </td>
                    <td className="metric-value text-text-secondary px-3 py-2">
                      {bucket.entry_count}
                    </td>
                    <td className="metric-value px-3 py-2">
                      {!bucket.has_entries ? (
                        <span className="text-text-muted">No entries</span>
                      ) : (
                        <span className="text-text-primary">
                          {Object.values(bucket.fields)
                            .map((s) => `${s.field_key}: ${formatStatValue(s)}`)
                            .join(' · ')}
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : null}
    </Card>
  );
}
