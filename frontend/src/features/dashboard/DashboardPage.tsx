import { Link } from 'react-router';
import { Area, AreaChart, CartesianGrid, Tooltip, XAxis, YAxis } from 'recharts';
import { ArrowRight, Info } from 'lucide-react';
import { ChartCard } from '../../components/ChartCard';
import { ScoreRing } from '../../components/ScoreRing';
import { Badge } from '../../components/ui/Badge';
import { Card } from '../../components/ui/Card';
import {
  SAMPLE_CATEGORIES,
  SAMPLE_KPI_CARDS,
  SAMPLE_LOGGED_COUNT,
  SAMPLE_SCORE,
  SAMPLE_WEEKLY_TREND,
} from '../../lib/sampleDashboardData';

function categoryBarColor(status: string): string {
  if (status === 'logged') return 'bg-score-strong';
  if (status === 'partial') return 'bg-score-steady';
  return 'bg-score-missing';
}

export function DashboardPage() {
  return (
    <div className="flex flex-col gap-5">
      <div
        role="note"
        className="bg-score-steady/10 border-score-steady/30 flex flex-col gap-2 rounded-[var(--radius-md)] border px-4 py-3 sm:flex-row sm:items-center sm:justify-between"
      >
        <div className="flex items-start gap-2.5">
          <Info className="text-score-steady mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <div className="text-xs leading-relaxed">
            <span className="text-text-primary font-semibold">
              SAMPLE DATA — M1 FOUNDATION PREVIEW:
            </span>{' '}
            <span className="text-text-secondary">
              Every figure below is synthetic placeholder data demonstrating layout and charts. No
              real personal records are shown. Live scoring arrives in Milestone M4.
            </span>
          </div>
        </div>
        <Link
          to="/settings"
          className="text-accent-hover hover:text-text-primary inline-flex shrink-0 items-center gap-1 text-xs font-medium transition-colors"
        >
          Configure targets
          <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
        </Link>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <Card className="lg:col-span-7">
          <div className="mb-4 flex items-center justify-between gap-2">
            <h2 className="text-text-primary text-[15px] font-semibold">Command Centre</h2>
            <Badge tone="steady">Sample Data</Badge>
          </div>
          <ScoreRing score={SAMPLE_SCORE} loggedCount={SAMPLE_LOGGED_COUNT} />
        </Card>

        <Card className="flex flex-col justify-between gap-4 lg:col-span-5">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-text-primary text-[15px] font-semibold">10-Category Snapshot</h2>
            <Badge tone="neutral">Synthetic</Badge>
          </div>
          <div className="grid grid-cols-5 gap-2">
            {SAMPLE_CATEGORIES.map((cat) => {
              const heightPct = cat.score === null ? 16 : Math.max(16, (cat.score / 10) * 100);
              return (
                <div key={cat.key} className="flex flex-col items-center gap-1.5">
                  <div className="bg-surface-elevated flex h-16 w-full items-end overflow-hidden rounded-[var(--radius-sm)] p-1">
                    <div
                      className={`w-full rounded-sm ${categoryBarColor(cat.status)}`}
                      style={{ height: `${heightPct}%` }}
                      title={`${cat.label}: ${cat.score ?? cat.status}`}
                    />
                  </div>
                  <span className="text-text-muted w-full truncate text-center text-[10px]">
                    {cat.label}
                  </span>
                  <span className="metric-value text-text-secondary text-[10px]">
                    {cat.score === null ? '—' : cat.score.toFixed(1)}
                  </span>
                </div>
              );
            })}
          </div>
        </Card>
      </div>

      <section
        aria-label="Sample KPI cards"
        className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6"
      >
        {SAMPLE_KPI_CARDS.map((kpi) => (
          <Card key={kpi.id} className="flex flex-col gap-1.5 p-4">
            <p className="text-text-muted text-xs font-medium">{kpi.label}</p>
            <p className="metric-value text-text-primary text-lg font-semibold">{kpi.value}</p>
            <p className="text-text-muted text-[11px]">{kpi.subtitle}</p>
          </Card>
        ))}
      </section>

      <ChartCard
        title="7-Day Sample Score Trend"
        subtitle="Synthetic demonstration series rendered with Recharts"
        headerRight={<Badge tone="steady">Sample Data</Badge>}
      >
        <AreaChart data={SAMPLE_WEEKLY_TREND} margin={{ top: 8, right: 12, left: -20, bottom: 0 }}>
          <defs>
            <linearGradient id="sampleScoreFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#6366f1" stopOpacity={0.35} />
              <stop offset="95%" stopColor="#6366f1" stopOpacity={0.02} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#1f2631" vertical={false} />
          <XAxis dataKey="day" stroke="#6e7b8f" fontSize={12} tickLine={false} axisLine={false} />
          <YAxis
            domain={[0, 100]}
            stroke="#6e7b8f"
            fontSize={12}
            tickLine={false}
            axisLine={false}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: '#181e27',
              border: '1px solid #252d3a',
              borderRadius: '10px',
              color: '#f3f5f8',
              fontSize: '12px',
            }}
          />
          <Area
            type="monotone"
            dataKey="score"
            stroke="#818cf8"
            strokeWidth={2}
            fill="url(#sampleScoreFill)"
          />
        </AreaChart>
      </ChartCard>
    </div>
  );
}
