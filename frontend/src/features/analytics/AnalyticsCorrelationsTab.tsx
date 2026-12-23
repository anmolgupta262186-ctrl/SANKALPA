import { Info } from 'lucide-react';
import { CartesianGrid, Scatter, ScatterChart, Tooltip, XAxis, YAxis, ZAxis } from 'recharts';
import { ChartCard } from '../../components/ChartCard';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { Select } from '../../components/ui/Select';
import type { AnalyticsCorrelationsRead } from '../../lib/platformTypes';

interface AnalyticsCorrelationsTabProps {
  data: AnalyticsCorrelationsRead | null;
  seriesX: string;
  seriesY: string;
  onSeriesChange: (x: string, y: string) => void;
  onAnalyze: () => void;
}

const TOOLTIP_STYLE = {
  backgroundColor: '#181e27',
  borderColor: '#252d3a',
  borderRadius: 8,
  fontSize: 11,
  color: '#f3f5f8',
};

export function AnalyticsCorrelationsTab({
  data,
  seriesX,
  seriesY,
  onSeriesChange,
  onAnalyze,
}: AnalyticsCorrelationsTabProps) {
  const options = data?.available_series ?? [];
  const selected = data?.selected ?? null;
  const scatterData =
    selected?.points.map((p) => ({
      date: p.record_date,
      x: Number(p.x),
      y: Number(p.y),
    })) ?? [];

  return (
    <div className="flex flex-col gap-5">
      <div
        role="note"
        className="bg-surface-elevated border-accent/30 flex items-start gap-2.5 rounded-[var(--radius-md)] border px-4 py-3 text-xs text-text-secondary"
      >
        <Info className="text-accent-hover mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
        <div>
          <p className="text-text-primary font-medium">Correlation ≠ Causation</p>
          <p className="text-text-muted mt-0.5 text-[11px]">
            {data?.causation_disclaimer ??
              'Correlation measures linear association only and does not imply causation.'}{' '}
            Requires at least{' '}
            <span className="metric-value text-text-secondary">
              n = {data?.min_required_samples ?? 14}
            </span>{' '}
            valid paired observations. Private trackers are never included.
          </p>
        </div>
      </div>

      <Card className="flex flex-wrap items-end gap-3 p-4">
        <div className="min-w-[200px] flex-1">
          <Select
            label="Series X"
            value={seriesX}
            onChange={(e) => onSeriesChange(e.target.value, seriesY)}
          >
            <option value="">Select series X...</option>
            {options.map((opt) => (
              <option key={opt.key} value={opt.key}>
                {opt.label}
              </option>
            ))}
          </Select>
        </div>
        <div className="min-w-[200px] flex-1">
          <Select
            label="Series Y"
            value={seriesY}
            onChange={(e) => onSeriesChange(seriesX, e.target.value)}
          >
            <option value="">Select series Y...</option>
            {options.map((opt) => (
              <option key={opt.key} value={opt.key}>
                {opt.label}
              </option>
            ))}
          </Select>
        </div>
        <Button
          variant="primary"
          size="sm"
          disabled={!seriesX || !seriesY || seriesX === seriesY}
          onClick={onAnalyze}
        >
          Compute Pearson r
        </Button>
      </Card>

      {selected && (
        <Card className="flex flex-col gap-4 p-4">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h3 className="text-text-primary text-sm font-semibold">
                {selected.series_x_label} vs {selected.series_y_label}
              </h3>
              <p className="text-text-secondary mt-0.5 text-xs">{selected.message}</p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              {selected.status === 'computed' && selected.pearson_r !== null && (
                <Badge
                  tone={
                    selected.direction === 'positive'
                      ? 'elite'
                      : selected.direction === 'negative'
                        ? 'drift'
                        : 'neutral'
                  }
                >
                  r = {selected.pearson_r}
                </Badge>
              )}
              {selected.status === 'insufficient_data' && (
                <Badge tone="steady">
                  Insufficient data ({selected.sample_size}/{selected.min_required})
                </Badge>
              )}
              {selected.status === 'zero_variance' && <Badge tone="neutral">Zero variance</Badge>}
              <Badge tone="neutral">n = {selected.sample_size}</Badge>
            </div>
          </div>

          {selected.status === 'computed' && scatterData.length > 0 ? (
            <ChartCard
              title="Paired Observations"
              subtitle={
                selected.date_from && selected.date_to
                  ? `${selected.date_from} to ${selected.date_to}`
                  : undefined
              }
              height={240}
            >
              <ScatterChart margin={{ top: 10, right: 16, bottom: 8, left: -12 }}>
                <CartesianGrid stroke="#1f2631" strokeDasharray="3 3" />
                <XAxis
                  type="number"
                  dataKey="x"
                  name={selected.series_x_label}
                  tick={{ fill: '#6e7b8f', fontSize: 10 }}
                  axisLine={{ stroke: '#252d3a' }}
                  tickLine={false}
                />
                <YAxis
                  type="number"
                  dataKey="y"
                  name={selected.series_y_label}
                  tick={{ fill: '#6e7b8f', fontSize: 10 }}
                  axisLine={{ stroke: '#252d3a' }}
                  tickLine={false}
                />
                <ZAxis range={[42, 42]} />
                <Tooltip
                  contentStyle={TOOLTIP_STYLE}
                  cursor={{ strokeDasharray: '3 3', stroke: '#364152' }}
                />
                <Scatter
                  name="Paired Day"
                  data={scatterData}
                  fill="#818cf8"
                  isAnimationActive={false}
                />
              </ScatterChart>
            </ChartCard>
          ) : selected.status === 'insufficient_data' ? (
            <div className="flex flex-col gap-2">
              <div className="bg-border-subtle h-2 w-full overflow-hidden rounded-full">
                <div
                  className="bg-warning h-full rounded-full"
                  style={{
                    width: `${Math.min(
                      100,
                      (selected.sample_size / Math.max(1, selected.min_required)) * 100,
                    )}%`,
                  }}
                />
              </div>
              <p className="text-text-muted text-[11px]">
                Need {Math.max(0, selected.min_required - selected.sample_size)} more overlapping
                day(s) before Pearson r is displayed.
              </p>
            </div>
          ) : null}
        </Card>
      )}

      <Card className="flex flex-col gap-3 p-4">
        <h3 className="text-text-primary text-sm font-semibold">
          Associations with Daily Performance Score
        </h3>
        {!data || data.discovered.length === 0 ? (
          <p className="text-text-muted text-xs">
            No compatible numeric tracker or reflection series available yet.
          </p>
        ) : (
          <ul className="divide-border-subtle divide-y text-xs">
            {data.discovered.map((item) => (
              <li
                key={item.series_x_key}
                className="flex flex-wrap items-center justify-between gap-2 py-2.5"
              >
                <div>
                  <button
                    type="button"
                    onClick={() => onSeriesChange(item.series_x_key, item.series_y_key)}
                    className="text-text-primary hover:text-accent-hover text-left font-medium"
                  >
                    {item.series_x_label}
                  </button>
                  <p className="text-text-muted text-[11px]">
                    n = <span className="metric-value">{item.sample_size}</span>
                    {item.date_from && item.date_to ? ` · ${item.date_from} → ${item.date_to}` : ''}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  {item.status === 'computed' && item.pearson_r !== null ? (
                    <Badge
                      tone={
                        item.direction === 'positive'
                          ? 'elite'
                          : item.direction === 'negative'
                            ? 'drift'
                            : 'neutral'
                      }
                    >
                      r = {item.pearson_r} · {item.strength}
                    </Badge>
                  ) : item.status === 'zero_variance' ? (
                    <Badge tone="neutral">Zero variance</Badge>
                  ) : (
                    <Badge tone="steady">
                      Need {Math.max(0, item.min_required - item.sample_size)} more
                    </Badge>
                  )}
                </div>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}
