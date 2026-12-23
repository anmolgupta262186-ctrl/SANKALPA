import { Link } from 'react-router';
import { Badge } from '../../components/ui/Badge';
import { Card } from '../../components/ui/Card';
import { resolveColorHex, type AnalyticsBreakdownRead } from '../../lib/platformTypes';

interface AnalyticsBreakdownTabProps {
  data: AnalyticsBreakdownRead;
}

export function AnalyticsBreakdownTab({ data }: AnalyticsBreakdownTabProps) {
  return (
    <div className="flex flex-col gap-5">
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Card className="flex flex-col gap-3 p-4">
          <h3 className="text-text-primary text-sm font-semibold">Workspace Summaries</h3>
          {data.workspaces.length === 0 ? (
            <p className="text-text-muted text-xs">No standard trackers in range.</p>
          ) : (
            <div className="flex flex-col gap-2">
              {data.workspaces.map((ws) => (
                <div
                  key={ws.group_id ?? 'standalone'}
                  className="bg-surface-elevated border-border-subtle flex flex-wrap items-center justify-between gap-2 rounded-[var(--radius-sm)] border px-3 py-2.5 text-xs"
                >
                  <div className="flex items-center gap-2 min-w-0">
                    <span
                      className="h-2.5 w-2.5 shrink-0 rounded-full"
                      style={{ backgroundColor: resolveColorHex(ws.color_token) }}
                      aria-hidden="true"
                    />
                    <span className="text-text-primary font-medium truncate">{ws.name}</span>
                    <Badge tone="neutral">{ws.tracker_count}</Badge>
                  </div>
                  <div className="metric-value text-text-secondary flex flex-wrap items-center gap-3 text-[11px]">
                    <span>Cov {ws.coverage_pct !== null ? `${ws.coverage_pct}%` : '—'}</span>
                    <span>
                      Comp {ws.completion_rate_pct !== null ? `${ws.completion_rate_pct}%` : '—'}
                    </span>
                    <span className="text-text-primary font-semibold">
                      Score {ws.avg_score ?? '—'}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>

        <Card className="flex flex-col gap-3 p-4">
          <h3 className="text-text-primary text-sm font-semibold">Category Summaries</h3>
          {data.categories.length === 0 ? (
            <p className="text-text-muted text-xs">No categories in range.</p>
          ) : (
            <div className="flex flex-col gap-2">
              {data.categories.map((cat) => (
                <div
                  key={cat.group_id ?? 'uncategorized'}
                  className="bg-surface-elevated border-border-subtle flex flex-wrap items-center justify-between gap-2 rounded-[var(--radius-sm)] border px-3 py-2.5 text-xs"
                >
                  <div className="flex items-center gap-2 min-w-0">
                    <span
                      className="h-2.5 w-2.5 shrink-0 rounded-full"
                      style={{ backgroundColor: resolveColorHex(cat.color_token) }}
                      aria-hidden="true"
                    />
                    <span className="text-text-primary font-medium truncate">{cat.name}</span>
                    <Badge tone="neutral">{cat.tracker_count}</Badge>
                  </div>
                  <div className="metric-value text-text-secondary flex flex-wrap items-center gap-3 text-[11px]">
                    <span>Cov {cat.coverage_pct !== null ? `${cat.coverage_pct}%` : '—'}</span>
                    <span>
                      Comp {cat.completion_rate_pct !== null ? `${cat.completion_rate_pct}%` : '—'}
                    </span>
                    <span className="text-text-primary font-semibold">
                      Score {cat.avg_score ?? '—'}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>

      <Card className="flex flex-col gap-3 p-4">
        <div className="flex items-center justify-between gap-2">
          <h3 className="text-text-primary text-sm font-semibold">Tracker Performance</h3>
          <span className="text-text-muted text-[11px]">
            Units and aggregation modes preserved per tracker
          </span>
        </div>
        {data.trackers.length === 0 ? (
          <p className="text-text-muted text-xs">
            Create standard trackers to view performance breakdowns. Private trackers are excluded.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[680px] text-left text-xs">
              <thead>
                <tr className="border-border-subtle text-text-muted border-b text-[11px]">
                  <th className="py-2 pr-3 font-medium">Tracker</th>
                  <th className="py-2 px-2 font-medium text-right">Logged / Sched</th>
                  <th className="py-2 px-2 font-medium text-right">Coverage</th>
                  <th className="py-2 px-2 font-medium text-right">Completion</th>
                  <th className="py-2 px-2 font-medium text-right">Metric</th>
                  <th className="py-2 px-2 font-medium text-right">Avg Rating</th>
                  <th className="py-2 px-2 font-medium text-right">Avg Score</th>
                  <th className="py-2 pl-2 font-medium text-right">Streak</th>
                </tr>
              </thead>
              <tbody className="divide-border-subtle divide-y">
                {data.trackers.map((t) => (
                  <tr key={t.tracker_id} className="hover:bg-surface-elevated/60">
                    <td className="py-2.5 pr-3">
                      <div className="flex items-center gap-2">
                        <span
                          className="h-2.5 w-2.5 shrink-0 rounded-full"
                          style={{ backgroundColor: resolveColorHex(t.color_token) }}
                          aria-hidden="true"
                        />
                        <div className="min-w-0">
                          <Link
                            to={`/trackers/${t.tracker_id}`}
                            className="text-text-primary hover:text-accent-hover font-medium"
                          >
                            {t.name}
                          </Link>
                          <div className="flex flex-wrap items-center gap-1.5 text-[10px] text-text-muted">
                            <span>{t.workspace_name}</span>
                            {t.is_archived && <Badge tone="neutral">Archived</Badge>}
                            {t.is_explicit_zero && <Badge tone="steady">0 logged</Badge>}
                          </div>
                        </div>
                      </div>
                    </td>
                    <td className="metric-value py-2.5 px-2 text-right text-text-secondary">
                      {t.logged_days}/{t.scheduled_days}
                    </td>
                    <td className="metric-value py-2.5 px-2 text-right text-text-primary">
                      {t.coverage_pct !== null ? `${t.coverage_pct}%` : '—'}
                    </td>
                    <td className="metric-value py-2.5 px-2 text-right text-text-primary">
                      {t.completion_rate_pct !== null ? `${t.completion_rate_pct}%` : '—'}
                    </td>
                    <td className="metric-value py-2.5 px-2 text-right text-text-secondary">
                      {t.metric_value !== null
                        ? `${t.metric_value}${t.primary_unit ? ` ${t.primary_unit}` : ''}`
                        : '—'}
                    </td>
                    <td className="metric-value py-2.5 px-2 text-right text-text-secondary">
                      {t.avg_rating ?? '—'}
                    </td>
                    <td className="metric-value py-2.5 px-2 text-right text-text-primary">
                      {t.avg_score ?? '—'}
                    </td>
                    <td className="metric-value py-2.5 pl-2 text-right text-status-complete">
                      {t.current_streak_days}d
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
