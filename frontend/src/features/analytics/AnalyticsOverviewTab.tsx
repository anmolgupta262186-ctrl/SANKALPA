import { Bar, BarChart, CartesianGrid, Line, LineChart, Tooltip, XAxis, YAxis } from 'recharts';
import { ChartCard } from '../../components/ChartCard';
import { Badge } from '../../components/ui/Badge';
import { Card } from '../../components/ui/Card';
import type { AnalyticsOverviewRead } from '../../lib/platformTypes';

interface AnalyticsOverviewTabProps {
  data: AnalyticsOverviewRead;
}

const TOOLTIP_STYLE = {
  backgroundColor: '#181e27',
  borderColor: '#252d3a',
  borderRadius: 8,
  fontSize: 11,
  color: '#f3f5f8',
};

export function AnalyticsOverviewTab({ data }: AnalyticsOverviewTabProps) {
  const scoreChartData = data.daily_scores.map((p) => ({
    date: p.record_date.slice(5),
    score: p.total_score !== null ? Number(p.total_score) : null,
    coverage: p.coverage_pct !== null ? Number(p.coverage_pct) : null,
  }));
  const hasValidScores = scoreChartData.some((p) => p.score !== null);

  const weekdayData = data.weekday_consistency.map((w) => ({
    day: w.label,
    coverage: w.coverage_pct !== null ? Number(w.coverage_pct) : 0,
    completion: w.completion_rate_pct !== null ? Number(w.completion_rate_pct) : 0,
    logged: w.logged_days,
    scheduled: w.scheduled_days,
  }));

  const ds = data.day_states;
  const totalDist = Math.max(
    1,
    ds.complete_days +
      ds.partial_days +
      ds.missed_days +
      ds.exempt_days +
      ds.unlogged_days +
      ds.not_scheduled_days,
  );

  const stateSegments = [
    { key: 'complete', label: 'Complete', count: ds.complete_days, color: '#10b981' },
    { key: 'partial', label: 'Partial', count: ds.partial_days, color: '#f59e0b' },
    { key: 'missed', label: 'Missed', count: ds.missed_days, color: '#f43f5e' },
    { key: 'exempt', label: 'Exempt', count: ds.exempt_days, color: '#475569' },
    { key: 'unlogged', label: 'Unlogged', count: ds.unlogged_days, color: '#1f2631' },
    {
      key: 'not_scheduled',
      label: 'Not Scheduled',
      count: ds.not_scheduled_days,
      color: '#334155',
    },
  ];

  return (
    <div className="flex flex-col gap-5">
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Card className="p-4">
          <p className="text-text-muted text-[11px]">Average Score</p>
          <p className="metric-value text-text-primary mt-1 text-2xl font-semibold">
            {data.avg_score ?? '—'}
          </p>
          <p className="text-text-muted mt-1 text-[11px]">
            {ds.valid_score_days} valid · {ds.insufficient_coverage_days} low coverage
          </p>
        </Card>
        <Card className="p-4">
          <p className="text-text-muted text-[11px]">Coverage Rate</p>
          <p className="metric-value text-text-primary mt-1 text-2xl font-semibold">
            {data.coverage_pct !== null ? `${data.coverage_pct}%` : '—'}
          </p>
          <p className="text-text-muted mt-1 text-[11px]">
            Completion:{' '}
            <span className="metric-value text-text-secondary">
              {data.completion_rate_pct !== null ? `${data.completion_rate_pct}%` : '—'}
            </span>
          </p>
        </Card>
        <Card className="p-4">
          <p className="text-text-muted text-[11px]">Consistency (14d)</p>
          <p className="metric-value text-text-primary mt-1 text-2xl font-semibold">
            {data.consistency_index_14d !== null ? `${data.consistency_index_14d}%` : '—'}
          </p>
          <p className="text-text-muted mt-1 text-[11px]">
            Stddev:{' '}
            <span className="metric-value text-text-secondary">{data.score_stddev ?? '—'}</span>
          </p>
        </Card>
        <Card className="p-4">
          <p className="text-text-muted text-[11px]">Active Streak</p>
          <p className="metric-value text-status-complete mt-1 text-2xl font-semibold">
            {data.current_streak_days}d
          </p>
          <p className="text-text-muted mt-1 text-[11px]">
            Best in range: <span className="metric-value">{data.longest_streak_days}d</span> ·{' '}
            <span className="metric-value">{data.total_entries}</span> entries
          </p>
        </Card>
      </div>

      <Card className="flex flex-col gap-3 p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-text-primary text-sm font-semibold">Day State Distribution</h3>
            <p className="text-text-muted text-[11px]">
              Unlogged, exempt, and unscheduled days never count as missed failures.
            </p>
          </div>
          <Badge tone="neutral">{ds.total_days} days</Badge>
        </div>
        <div
          className="flex h-3 w-full overflow-hidden rounded-full bg-surface-elevated"
          role="img"
          aria-label="Day state distribution bar"
        >
          {stateSegments.map((seg) =>
            seg.count > 0 ? (
              <div
                key={seg.key}
                style={{
                  width: `${(seg.count / totalDist) * 100}%`,
                  backgroundColor: seg.color,
                }}
                title={`${seg.label}: ${seg.count} days`}
              />
            ) : null,
          )}
        </div>
        <div className="grid grid-cols-2 gap-2 text-xs sm:grid-cols-3 lg:grid-cols-6">
          {stateSegments.map((seg) => (
            <div
              key={seg.key}
              className="bg-surface-elevated border-border-subtle flex items-center justify-between rounded-[var(--radius-sm)] border px-2.5 py-1.5"
            >
              <span className="text-text-secondary inline-flex items-center gap-1.5 truncate text-[11px]">
                <span
                  className="h-2 w-2 shrink-0 rounded-full"
                  style={{ backgroundColor: seg.color }}
                  aria-hidden="true"
                />
                {seg.label}
              </span>
              <span className="metric-value text-text-primary font-semibold">{seg.count}</span>
            </div>
          ))}
        </div>
      </Card>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <div className="lg:col-span-7">
          {hasValidScores ? (
            <ChartCard
              title="Performance Score & Coverage Trend"
              subtitle="Immutable daily score snapshots. Missing or insufficient-coverage days appear as honest gaps."
              height={240}
            >
              <LineChart data={scoreChartData} margin={{ top: 8, right: 12, bottom: 0, left: -18 }}>
                <CartesianGrid stroke="#1f2631" strokeDasharray="3 3" vertical={false} />
                <XAxis
                  dataKey="date"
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
                  name="Score"
                  stroke="#6366f1"
                  strokeWidth={2}
                  dot={{ r: 2.5, fill: '#818cf8' }}
                  connectNulls={false}
                  isAnimationActive={false}
                />
                <Line
                  type="monotone"
                  dataKey="coverage"
                  name="Coverage %"
                  stroke="#38bdf8"
                  strokeWidth={1.5}
                  strokeDasharray="4 4"
                  dot={false}
                  connectNulls={false}
                  isAnimationActive={false}
                />
              </LineChart>
            </ChartCard>
          ) : (
            <Card className="flex h-full min-h-[240px] flex-col items-center justify-center p-6 text-center text-xs">
              <p className="text-text-primary font-semibold">No valid scored days yet</p>
              <p className="text-text-muted mt-1 max-w-sm">
                Opt trackers into scoring and log entries covering your threshold to populate score
                trends. Unlogged days stay blank instead of zero.
              </p>
            </Card>
          )}
        </div>

        <div className="lg:col-span-5">
          <ChartCard
            title="Weekday Consistency"
            subtitle="Coverage % and completion rate % across Mon–Sun (exempt days excluded)."
            height={240}
          >
            <BarChart data={weekdayData} margin={{ top: 8, right: 8, bottom: 0, left: -20 }}>
              <CartesianGrid stroke="#1f2631" strokeDasharray="3 3" vertical={false} />
              <XAxis
                dataKey="day"
                tick={{ fill: '#6e7b8f', fontSize: 10 }}
                axisLine={{ stroke: '#252d3a' }}
                tickLine={false}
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
                radius={[4, 4, 0, 0]}
                isAnimationActive={false}
              />
              <Bar
                dataKey="completion"
                name="Completion %"
                fill="#10b981"
                radius={[4, 4, 0, 0]}
                isAnimationActive={false}
              />
            </BarChart>
          </ChartCard>
        </div>
      </div>

      <Card className="grid grid-cols-2 gap-3 p-4 text-xs sm:grid-cols-3 lg:grid-cols-6">
        <div>
          <p className="text-text-muted text-[11px]">Best Score</p>
          <p className="metric-value text-text-primary mt-0.5 text-sm font-semibold">
            {data.best_score ?? '—'}
          </p>
          {data.best_score_date && (
            <p className="metric-value text-text-muted text-[10px]">{data.best_score_date}</p>
          )}
        </div>
        <div>
          <p className="text-text-muted text-[11px]">Output Quality</p>
          <p className="metric-value text-text-primary mt-0.5 text-sm font-semibold">
            {data.avg_output_quality_index ?? '—'}
          </p>
        </div>
        <div>
          <p className="text-text-muted text-[11px]">Daily Reflections</p>
          <p className="metric-value text-text-primary mt-0.5 text-sm font-semibold">
            {data.reflections.daily_count}
          </p>
        </div>
        <div>
          <p className="text-text-muted text-[11px]">Weekly / Monthly</p>
          <p className="metric-value text-text-primary mt-0.5 text-sm font-semibold">
            {data.reflections.weekly_count} / {data.reflections.monthly_count}
          </p>
        </div>
        <div>
          <p className="text-text-muted text-[11px]">Avg Mood / Energy</p>
          <p className="metric-value text-text-primary mt-0.5 text-sm font-semibold">
            {data.reflections.avg_mood ?? '—'} / {data.reflections.avg_energy ?? '—'}
          </p>
        </div>
        <div>
          <p className="text-text-muted text-[11px]">Honesty Checks</p>
          <p className="metric-value text-status-complete mt-0.5 text-sm font-semibold">
            {data.reflections.honesty_checks_completed}
          </p>
        </div>
      </Card>
    </div>
  );
}
