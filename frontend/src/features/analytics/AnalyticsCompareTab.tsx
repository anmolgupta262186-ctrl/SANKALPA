import { ArrowDown, ArrowUp, Minus } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, Tooltip, XAxis, YAxis } from 'recharts';
import { ChartCard } from '../../components/ChartCard';
import { Badge } from '../../components/ui/Badge';
import { Card } from '../../components/ui/Card';
import { Select } from '../../components/ui/Select';
import type { AnalyticsCompareRead } from '../../lib/platformTypes';

interface AnalyticsCompareTabProps {
  data: AnalyticsCompareRead | null;
  preset: string;
  onPresetChange: (preset: string) => void;
}

const TOOLTIP_STYLE = {
  backgroundColor: '#181e27',
  borderColor: '#252d3a',
  borderRadius: 8,
  fontSize: 11,
  color: '#f3f5f8',
};

export function AnalyticsCompareTab({ data, preset, onPresetChange }: AnalyticsCompareTabProps) {
  const chartData =
    data?.deltas
      .filter((d) => ['avg_score', 'coverage_pct', 'completion_rate_pct'].includes(d.metric_key))
      .map((d) => ({
        metric: d.label,
        periodA: d.period_a !== null ? Number(d.period_a) : 0,
        periodB: d.period_b !== null ? Number(d.period_b) : 0,
      })) ?? [];

  return (
    <div className="flex flex-col gap-5">
      <Card className="flex flex-wrap items-end justify-between gap-3 p-4">
        <div className="max-w-xs">
          <Select
            label="Comparison Window"
            value={preset}
            onChange={(e) => onPresetChange(e.target.value)}
          >
            <option value="wow">Week over Week (7d vs prior 7d)</option>
            <option value="mom">Month over Month (30d vs prior 30d)</option>
            <option value="qoq">Quarter over Quarter (90d vs prior 90d)</option>
          </Select>
        </div>
        {data && (
          <div className="flex flex-wrap items-center gap-2 text-[11px] text-text-secondary">
            <Badge tone="neutral">
              A: {data.period_a.from_date} → {data.period_a.to_date}
            </Badge>
            <Badge tone="accent">
              B: {data.period_b.from_date} → {data.period_b.to_date}
            </Badge>
          </div>
        )}
      </Card>

      {!data ? (
        <Card className="p-8 text-center text-xs text-text-muted">No comparison data yet.</Card>
      ) : (
        <>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {data.deltas.map((d) => (
              <Card key={d.metric_key} className="flex flex-col gap-2 p-4 text-xs">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-text-muted text-[11px]">{d.label}</span>
                  {d.direction === 'up' && (
                    <Badge tone="elite">
                      <ArrowUp className="h-3 w-3" aria-hidden="true" />
                      {d.delta !== null ? `+${d.delta}` : ''}
                    </Badge>
                  )}
                  {d.direction === 'down' && (
                    <Badge tone="drift">
                      <ArrowDown className="h-3 w-3" aria-hidden="true" />
                      {d.delta}
                    </Badge>
                  )}
                  {d.direction === 'flat' && (
                    <Badge tone="neutral">
                      <Minus className="h-3 w-3" aria-hidden="true" />0
                    </Badge>
                  )}
                  {d.direction === 'unavailable' && <Badge tone="neutral">N/A</Badge>}
                </div>
                <div className="metric-value flex items-baseline justify-between gap-2">
                  <span className="text-text-primary text-xl font-semibold">
                    {d.period_b !== null ? `${d.period_b}${d.unit ? ` ${d.unit}` : ''}` : '—'}
                  </span>
                  <span className="text-text-muted text-[11px]">
                    vs {d.period_a !== null ? `${d.period_a}${d.unit ? ` ${d.unit}` : ''}` : '—'}
                    {d.pct_change !== null ? ` (${d.pct_change}%)` : ''}
                  </span>
                </div>
              </Card>
            ))}
          </div>

          <ChartCard
            title="Period A vs Period B"
            subtitle="Side-by-side comparison on 0–100 scale (missing periods stay unavailable)."
            height={240}
          >
            <BarChart data={chartData} margin={{ top: 8, right: 12, bottom: 0, left: -18 }}>
              <CartesianGrid stroke="#1f2631" strokeDasharray="3 3" vertical={false} />
              <XAxis
                dataKey="metric"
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
                dataKey="periodA"
                name="Period A"
                fill="#475569"
                radius={[4, 4, 0, 0]}
                isAnimationActive={false}
              />
              <Bar
                dataKey="periodB"
                name="Period B"
                fill="#6366f1"
                radius={[4, 4, 0, 0]}
                isAnimationActive={false}
              />
            </BarChart>
          </ChartCard>
        </>
      )}
    </div>
  );
}
