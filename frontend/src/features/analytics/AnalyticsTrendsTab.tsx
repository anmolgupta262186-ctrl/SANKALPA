import { Bar, BarChart, CartesianGrid, Line, LineChart, Tooltip, XAxis, YAxis } from 'recharts';
import { ChartCard } from '../../components/ChartCard';
import { Badge } from '../../components/ui/Badge';
import { Card } from '../../components/ui/Card';
import { Select } from '../../components/ui/Select';
import type {
  AnalyticsGranularity,
  AnalyticsTrendsRead,
  TrackerRead,
  WorkspaceRead,
} from '../../lib/platformTypes';

interface AnalyticsTrendsTabProps {
  data: AnalyticsTrendsRead | null;
  granularity: AnalyticsGranularity;
  scopeValue: string;
  standardTrackers: TrackerRead[];
  workspaces: WorkspaceRead[];
  onGranularityChange: (g: AnalyticsGranularity) => void;
  onScopeChange: (val: string) => void;
}

const TOOLTIP_STYLE = {
  backgroundColor: '#181e27',
  borderColor: '#252d3a',
  borderRadius: 8,
  fontSize: 11,
  color: '#f3f5f8',
};

export function AnalyticsTrendsTab({
  data,
  granularity,
  scopeValue,
  standardTrackers,
  workspaces,
  onGranularityChange,
  onScopeChange,
}: AnalyticsTrendsTabProps) {
  const buckets = data?.buckets ?? [];
  const chartData = buckets.map((b) => ({
    label: b.bucket_key,
    score: b.avg_score !== null ? Number(b.avg_score) : null,
    coverage: b.coverage_pct !== null ? Number(b.coverage_pct) : null,
    completion: b.completion_rate_pct !== null ? Number(b.completion_rate_pct) : null,
    metric: b.metric_value !== null ? Number(b.metric_value) : null,
    hasData: b.has_data,
    isZero: b.is_explicit_zero,
  }));

  const hasScore = chartData.some((p) => p.score !== null);
  const hasMetric = chartData.some((p) => p.metric !== null);
  const zeroBuckets = buckets.filter((b) => b.is_explicit_zero).length;

  return (
    <div className="flex flex-col gap-5">
      <Card className="flex flex-wrap items-end justify-between gap-3 p-4">
        <div className="flex flex-wrap items-end gap-3">
          <Select
            label="Granularity"
            value={granularity}
            onChange={(e) => onGranularityChange(e.target.value as AnalyticsGranularity)}
          >
            <option value="daily">Daily</option>
            <option value="weekly">Weekly</option>
            <option value="monthly">Monthly</option>
            <option value="yearly">Yearly</option>
          </Select>
          <div className="min-w-[220px]">
            <Select
              label="Scope"
              value={scopeValue}
              onChange={(e) => onScopeChange(e.target.value)}
            >
              <option value="overall">Overall (standard trackers)</option>
              {workspaces.length > 0 && (
                <optgroup label="Workspaces">
                  {workspaces.map((ws) => (
                    <option key={ws.id} value={`workspace:${ws.id}`}>
                      {ws.name}
                    </option>
                  ))}
                </optgroup>
              )}
              {standardTrackers.length > 0 && (
                <optgroup label="Trackers">
                  {standardTrackers.map((t) => (
                    <option key={t.id} value={`tracker:${t.id}`}>
                      {t.name}
                    </option>
                  ))}
                </optgroup>
              )}
            </Select>
          </div>
        </div>
        {data && (
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <Badge tone="neutral">{buckets.length} buckets</Badge>
            {data.metric_unit && (
              <Badge tone="accent">
                {data.metric_aggregation_mode?.toUpperCase()} · {data.metric_unit}
              </Badge>
            )}
            {zeroBuckets > 0 && <Badge tone="steady">{zeroBuckets} explicit zero</Badge>}
          </div>
        )}
      </Card>

      {buckets.length === 0 ? (
        <Card className="p-8 text-center text-xs text-text-muted">
          No trend data found for the selected range and scope.
        </Card>
      ) : (
        <>
          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            {hasScore ? (
              <ChartCard
                title={`Score Trend (${granularity})`}
                subtitle="Average score from immutable snapshots; missing buckets remain gaps."
                height={240}
              >
                <LineChart data={chartData} margin={{ top: 8, right: 12, bottom: 0, left: -18 }}>
                  <CartesianGrid stroke="#1f2631" strokeDasharray="3 3" vertical={false} />
                  <XAxis
                    dataKey="label"
                    tick={{ fill: '#6e7b8f', fontSize: 10 }}
                    axisLine={{ stroke: '#252d3a' }}
                    tickLine={false}
                    minTickGap={18}
                  />
                  <YAxis
                    domain={[0, 100]}
                    tick={{ fill: '#6e7b8f', fontSize: 10 }}
                    axisLine={false}
                    tickLine={false}
                  />
                  <Tooltip contentStyle={TOOLTIP_STYLE} />
                  <Line
                    type="monotone"
                    dataKey="score"
                    name="Avg Score"
                    stroke="#6366f1"
                    strokeWidth={2}
                    dot={{ r: 2.5, fill: '#818cf8' }}
                    connectNulls={false}
                    isAnimationActive={false}
                  />
                </LineChart>
              </ChartCard>
            ) : (
              <Card className="flex min-h-[240px] flex-col items-center justify-center p-6 text-center text-xs">
                <p className="text-text-primary font-semibold">No scored snapshots in scope</p>
                <p className="text-text-muted mt-1">
                  Scoring stays strictly opt-in; tracking trends appear in the coverage chart.
                </p>
              </Card>
            )}

            <ChartCard
              title="Coverage & Completion"
              subtitle="Logged scheduled coverage % and completed / logged ratio."
              height={240}
            >
              <BarChart data={chartData} margin={{ top: 8, right: 8, bottom: 0, left: -18 }}>
                <CartesianGrid stroke="#1f2631" strokeDasharray="3 3" vertical={false} />
                <XAxis
                  dataKey="label"
                  tick={{ fill: '#6e7b8f', fontSize: 10 }}
                  axisLine={{ stroke: '#252d3a' }}
                  tickLine={false}
                  minTickGap={18}
                />
                <YAxis
                  domain={[0, 100]}
                  tick={{ fill: '#6e7b8f', fontSize: 10 }}
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip contentStyle={TOOLTIP_STYLE} />
                <Bar
                  dataKey="coverage"
                  name="Coverage %"
                  fill="#38bdf8"
                  radius={[3, 3, 0, 0]}
                  isAnimationActive={false}
                />
                <Bar
                  dataKey="completion"
                  name="Completion %"
                  fill="#10b981"
                  radius={[3, 3, 0, 0]}
                  isAnimationActive={false}
                />
              </BarChart>
            </ChartCard>
          </div>

          {data?.scope === 'tracker' && hasMetric && (
            <ChartCard
              title={`${data.scope_name ?? 'Tracker'} Metric Trend`}
              subtitle={`Exact Decimal ${data.metric_aggregation_mode?.toUpperCase() ?? 'SUM'}${data.metric_unit ? ` (${data.metric_unit})` : ''}. Explicit zero stays plotted at 0; unlogged stays blank.`}
              height={240}
            >
              <LineChart data={chartData} margin={{ top: 8, right: 12, bottom: 0, left: -12 }}>
                <CartesianGrid stroke="#1f2631" strokeDasharray="3 3" vertical={false} />
                <XAxis
                  dataKey="label"
                  tick={{ fill: '#6e7b8f', fontSize: 10 }}
                  axisLine={{ stroke: '#252d3a' }}
                  tickLine={false}
                  minTickGap={18}
                />
                <YAxis tick={{ fill: '#6e7b8f', fontSize: 10 }} axisLine={false} tickLine={false} />
                <Tooltip contentStyle={TOOLTIP_STYLE} />
                <Line
                  type="monotone"
                  dataKey="metric"
                  name={data.metric_unit ? `Value (${data.metric_unit})` : 'Value'}
                  stroke="#10b981"
                  strokeWidth={2}
                  dot={{ r: 2.5, fill: '#10b981' }}
                  connectNulls={false}
                  isAnimationActive={false}
                />
              </LineChart>
            </ChartCard>
          )}
        </>
      )}
    </div>
  );
}
