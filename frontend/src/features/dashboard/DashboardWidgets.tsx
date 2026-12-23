import { Link, useNavigate } from 'react-router';
import { ArrowRight, Plus, ShieldCheck } from 'lucide-react';
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { ScoreRing } from '../../components/ScoreRing';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import {
  resolveColorHex,
  type DashboardTodayRead,
  type DashboardWidgetRead,
  type TrackerRead,
} from '../../lib/platformTypes';
import { HeatmapGrid } from '../calendar/HeatmapGrid';

export function getWidgetTitle(widget: DashboardWidgetRead, data: DashboardTodayRead): string {
  if (widget.title_override && widget.title_override.trim()) {
    return widget.title_override.trim();
  }
  const tid = widget.config_json.tracker_id ? String(widget.config_json.tracker_id) : '';
  const wid = widget.config_json.workspace_id ? String(widget.config_json.workspace_id) : '';
  switch (widget.widget_type) {
    case 'score_ring':
      return 'Daily Progress';
    case 'calendar_heatmap':
      return tid && data.tracker_snapshots[tid]
        ? `${data.tracker_snapshots[tid].tracker_name} Activity`
        : 'Activity Heatmap (13w)';
    case 'tracker_kpi':
      return tid && data.tracker_snapshots[tid]
        ? data.tracker_snapshots[tid].tracker_name
        : 'Tracker KPI';
    case 'tracker_quick_log':
      return tid && data.tracker_snapshots[tid]
        ? `Quick Log: ${data.tracker_snapshots[tid].tracker_name}`
        : 'Quick Log';
    case 'workspace_summary':
      return wid && data.workspace_snapshots[wid]
        ? data.workspace_snapshots[wid].name
        : 'Workspaces';
    case 'streak_xp':
      return 'Level, XP & Streak';
    case 'daily_notes':
      return 'Recent Calendar Notes';
    case 'analytics_trend':
      return widget.config_json.window === '7d' ? 'Score Trend (7d)' : 'Score Trend (30d)';
  }
}

export function renderWidgetBody(params: {
  widget: DashboardWidgetRead;
  data: DashboardTodayRead;
  standardTrackers: TrackerRead[];
  onQuickLog: (tracker: TrackerRead) => void;
}) {
  const { widget, data, standardTrackers, onQuickLog } = params;
  return (
    <WidgetBodyInner
      widget={widget}
      data={data}
      standardTrackers={standardTrackers}
      onQuickLog={onQuickLog}
    />
  );
}

// eslint-disable-next-line react-refresh/only-export-components
function WidgetBodyInner({
  widget,
  data,
  standardTrackers,
  onQuickLog,
}: {
  widget: DashboardWidgetRead;
  data: DashboardTodayRead;
  standardTrackers: TrackerRead[];
  onQuickLog: (tracker: TrackerRead) => void;
}) {
  const navigate = useNavigate();
  const tid = widget.config_json.tracker_id ? String(widget.config_json.tracker_id) : '';
  const wid = widget.config_json.workspace_id ? String(widget.config_json.workspace_id) : '';

  if (widget.widget_type === 'score_ring') {
    const s = data.today_summary;
    const sc = data.today_score ?? null;
    const hasScored =
      sc !== null && (sc.opted_in_trackers_count > 0 || sc.scheduled_scored_count > 0);
    const numericScore = sc && sc.total_score !== null ? Number(sc.total_score) : null;
    const covNum = sc ? Number(sc.coverage_pct) : null;
    const minCovNum = sc ? Number(sc.min_coverage_pct_snapshot) : null;
    return (
      <div className="flex flex-col gap-3">
        <div className="flex flex-wrap items-center gap-5">
          <ScoreRing
            score={sc ? numericScore : null}
            loggedCount={sc ? sc.active_trackers_count : s.logged_today}
            totalCategories={
              sc
                ? Math.max(sc.scheduled_scored_count, sc.active_trackers_count, 1)
                : Math.max(s.scheduled_today, s.total_standard_trackers, 1)
            }
            label="Daily Performance Score"
            coveragePct={hasScored ? covNum : null}
            minCoveragePct={minCovNum}
            isValidDay={sc ? sc.is_valid_day : undefined}
            formulaVersion={sc ? sc.formula_version : null}
            partialCount={sc ? sc.partial_count : 0}
            hasScoredTrackers={sc ? hasScored : false}
            missingPolicy={sc ? sc.missing_policy_used : null}
          />
          <div className="grid min-w-[160px] flex-1 grid-cols-2 gap-2.5 text-xs">
            <div className="bg-surface-elevated border-border-subtle rounded-[var(--radius-sm)] border p-2.5">
              <p className="text-text-muted text-[11px]">Logged Today</p>
              <p className="metric-value text-text-primary mt-0.5 text-base font-semibold">
                {s.logged_today}/{s.scheduled_today}
              </p>
            </div>
            <div className="bg-surface-elevated border-border-subtle rounded-[var(--radius-sm)] border p-2.5">
              <p className="text-text-muted text-[11px]">Coverage</p>
              <p className="metric-value text-text-primary mt-0.5 text-base font-semibold">
                {sc && hasScored ? `${sc.coverage_pct}%` : '—'}
              </p>
            </div>
            <div className="bg-surface-elevated border-border-subtle rounded-[var(--radius-sm)] border p-2.5">
              <p className="text-text-muted text-[11px]">Consistency 14d</p>
              <p className="metric-value text-text-primary mt-0.5 text-sm font-semibold">
                {sc && sc.consistency_index_14d !== null ? `${sc.consistency_index_14d}%` : '—'}
              </p>
            </div>
            <div className="bg-surface-elevated border-border-subtle rounded-[var(--radius-sm)] border p-2.5">
              <p className="text-text-muted text-[11px]">Entries Today</p>
              <p className="metric-value text-text-secondary mt-0.5 text-sm font-semibold">
                {s.total_entries_today}
              </p>
            </div>
          </div>
        </div>
        <div className="flex flex-wrap justify-end gap-3 text-[11px] font-medium">
          <Link
            to={`/daily/${data.today}`}
            className="text-accent-hover hover:text-text-primary inline-flex items-center gap-1"
          >
            View Breakdown & Reflection
            <ArrowRight className="h-3 w-3" aria-hidden="true" />
          </Link>
          <Link
            to="/scoring"
            className="text-text-secondary hover:text-text-primary inline-flex items-center gap-1"
          >
            Configure Scoring
            <ArrowRight className="h-3 w-3" aria-hidden="true" />
          </Link>
        </div>
      </div>
    );
  }

  if (widget.widget_type === 'calendar_heatmap') {
    const days = tid ? (data.tracker_heatmaps[tid] ?? data.recent_heatmap) : data.recent_heatmap;
    return (
      <div className="flex flex-col gap-2">
        <HeatmapGrid
          days={days}
          weekStartDay={data.week_start_day}
          today={data.today}
          compact={true}
          showLegend={true}
          ariaLabel={tid ? 'Tracker 13-week heatmap' : 'Overall 13-week heatmap'}
          onSelectDate={(d) => navigate(`/daily/${d}`)}
        />
        <div className="flex justify-end">
          <Link
            to="/calendar?view=year"
            className="text-accent-hover hover:text-text-primary inline-flex items-center gap-1 text-[11px] font-medium"
          >
            Full year heatmap
            <ArrowRight className="h-3 w-3" aria-hidden="true" />
          </Link>
        </div>
      </div>
    );
  }

  if (widget.widget_type === 'tracker_kpi') {
    const snap = tid ? data.tracker_snapshots[tid] : undefined;
    if (!snap) {
      return (
        <p className="text-text-muted text-xs">
          Target tracker is unavailable or archived. Remove or reconfigure this widget.
        </p>
      );
    }
    return (
      <div className="flex flex-col gap-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <Badge
            tone={
              snap.today_status_kind === 'complete'
                ? 'elite'
                : snap.today_status_kind === 'partial'
                  ? 'steady'
                  : snap.today_status_kind === 'missed'
                    ? 'drift'
                    : 'neutral'
            }
          >
            {snap.today_status_label}
          </Badge>
          <span className="metric-value text-text-secondary text-xs">
            {snap.today_entry_count} {snap.today_entry_count === 1 ? 'entry' : 'entries'} today
          </span>
        </div>
        <div className="grid grid-cols-3 gap-2 text-xs">
          <div className="bg-surface-elevated border-border-subtle rounded-[var(--radius-sm)] border p-2.5">
            <p className="text-text-muted text-[10px]">7d Logged</p>
            <p className="metric-value text-text-primary mt-0.5 text-sm font-semibold">
              {snap.logged_days_7d}/7
            </p>
          </div>
          <div className="bg-surface-elevated border-border-subtle rounded-[var(--radius-sm)] border p-2.5">
            <p className="text-text-muted text-[10px]">30d Logged</p>
            <p className="metric-value text-text-primary mt-0.5 text-sm font-semibold">
              {snap.logged_days_30d}/30
            </p>
          </div>
          <div className="bg-surface-elevated border-border-subtle rounded-[var(--radius-sm)] border p-2.5">
            <p className="text-text-muted text-[10px]">Streak</p>
            <p className="metric-value text-status-complete mt-0.5 text-sm font-semibold">
              {snap.current_streak_days}d
            </p>
          </div>
        </div>
        {snap.today_aggregated_value !== null && (
          <p className="text-text-secondary text-xs">
            Today value:{' '}
            <span className="metric-value text-text-primary font-semibold">
              {snap.today_aggregated_value}
              {snap.primary_unit ? ` ${snap.primary_unit}` : ''}
            </span>
          </p>
        )}
        <Link
          to={`/trackers/${snap.tracker_id}`}
          className="text-accent-hover hover:text-text-primary inline-flex items-center gap-1 text-[11px] font-medium"
        >
          Open tracker
          <ArrowRight className="h-3 w-3" aria-hidden="true" />
        </Link>
      </div>
    );
  }

  if (widget.widget_type === 'tracker_quick_log') {
    const snap = tid ? data.tracker_snapshots[tid] : undefined;
    const tracker = tid ? standardTrackers.find((t) => t.id === tid) : undefined;
    if (!snap || !tracker) {
      return (
        <p className="text-text-muted text-xs">
          Target tracker is unavailable. Remove or reconfigure this widget.
        </p>
      );
    }
    return (
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <span
            className="h-3 w-3 shrink-0 rounded-full"
            style={{ backgroundColor: resolveColorHex(snap.tracker_color_token) }}
            aria-hidden="true"
          />
          <div>
            <p className="text-text-primary text-xs font-medium">{snap.today_status_label}</p>
            <p className="text-text-muted metric-value text-[11px]">
              {snap.today_entry_count} logged today · {snap.current_streak_days}d streak
            </p>
          </div>
        </div>
        <Button variant="primary" size="sm" onClick={() => onQuickLog(tracker)}>
          <Plus className="h-3.5 w-3.5" aria-hidden="true" />
          Log
        </Button>
      </div>
    );
  }

  if (widget.widget_type === 'workspace_summary') {
    const list = wid
      ? data.workspace_snapshots[wid]
        ? [data.workspace_snapshots[wid]]
        : []
      : Object.values(data.workspace_snapshots);
    if (list.length === 0) {
      return (
        <p className="text-text-muted text-xs">
          No active workspaces yet. Create a workspace to group your trackers.
        </p>
      );
    }
    return (
      <ul className="flex flex-col gap-2">
        {list.map((ws) => (
          <li key={ws.workspace_id}>
            <Link
              to={`/w/${ws.slug}`}
              className="bg-surface-elevated border-border-subtle hover:bg-surface-hover flex items-center justify-between rounded-[var(--radius-sm)] border px-3 py-2 text-xs transition-colors"
            >
              <div className="flex min-w-0 items-center gap-2">
                <span
                  className="h-2.5 w-2.5 shrink-0 rounded-full"
                  style={{ backgroundColor: resolveColorHex(ws.color_token) }}
                  aria-hidden="true"
                />
                <span className="text-text-primary truncate font-medium">{ws.name}</span>
              </div>
              <span className="metric-value text-text-muted shrink-0 text-[11px]">
                {ws.logged_today}/{ws.scheduled_today} today · {ws.entries_last_7d} (7d)
              </span>
            </Link>
          </li>
        ))}
      </ul>
    );
  }

  if (widget.widget_type === 'streak_xp') {
    const st = data.overall_streak;
    const g = data.gamification ?? null;
    return (
      <div className="flex flex-col gap-3">
        <div className="grid grid-cols-3 gap-2 text-xs">
          <div className="bg-surface-elevated border-border-subtle rounded-[var(--radius-sm)] border p-2.5">
            <p className="text-text-muted text-[10px]">Streak</p>
            <p className="metric-value text-status-complete mt-0.5 text-base font-semibold">
              {st.current_active_streak_days}d
            </p>
          </div>
          <div className="bg-surface-elevated border-border-subtle rounded-[var(--radius-sm)] border p-2.5">
            <p className="text-text-muted text-[10px]">Active 30d</p>
            <p className="metric-value text-text-primary mt-0.5 text-base font-semibold">
              {st.active_days_last_30d}
            </p>
          </div>
          <div className="bg-surface-elevated border-border-subtle rounded-[var(--radius-sm)] border p-2.5">
            <p className="text-text-muted text-[10px]">Entries 30d</p>
            <p className="metric-value text-text-primary mt-0.5 text-base font-semibold">
              {st.total_entries_last_30d}
            </p>
          </div>
        </div>
        {g ? (
          <div className="bg-surface-elevated border-border-subtle flex flex-col gap-2 rounded-[var(--radius-sm)] border p-2.5 text-xs">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="metric-value text-accent-hover font-semibold">Lv {g.level}</span>
                <span className="metric-value text-text-secondary text-[11px]">
                  {g.total_xp.toLocaleString()} XP
                </span>
                {!g.gamification_enabled && <Badge tone="neutral">Paused</Badge>}
              </div>
              <span className="text-text-muted metric-value text-[11px]">
                {g.unlocked_achievements}/{g.total_achievements} badges
              </span>
            </div>
            <div
              className="bg-border-subtle h-1.5 w-full overflow-hidden rounded-full"
              role="progressbar"
              aria-label={`Level ${g.level} XP progress`}
              aria-valuenow={Math.round(Number(g.progress_pct))}
              aria-valuemin={0}
              aria-valuemax={100}
            >
              <div
                className="bg-accent h-full rounded-full transition-all duration-300"
                style={{ width: `${Math.min(100, Math.max(0, Number(g.progress_pct)))}%` }}
              />
            </div>
            <div className="flex items-center justify-between text-[11px]">
              <span className="text-text-muted inline-flex items-center gap-1">
                <ShieldCheck className="text-status-complete h-3 w-3" aria-hidden="true" />
                {g.grace_tokens_available} grace token ready
              </span>
              <Link
                to="/analytics?tab=progression"
                className="text-accent-hover hover:text-text-primary inline-flex items-center gap-1 font-medium"
              >
                Progression
                <ArrowRight className="h-3 w-3" aria-hidden="true" />
              </Link>
            </div>
          </div>
        ) : (
          <Link
            to="/analytics?tab=progression"
            className="text-accent-hover hover:text-text-primary inline-flex items-center gap-1 text-[11px] font-medium"
          >
            Open Progression & XP
            <ArrowRight className="h-3 w-3" aria-hidden="true" />
          </Link>
        )}
      </div>
    );
  }

  if (widget.widget_type === 'analytics_trend') {
    const win = widget.config_json.window === '7d' ? 7 : 30;
    const raw = (data.analytics_trend_30d ?? []).slice(-win);
    const chartData = raw.map((pt) => ({
      date: pt.record_date.slice(5),
      score: pt.total_score !== null ? Number(pt.total_score) : null,
      logged: pt.logged_count,
    }));
    const validCount = chartData.filter((p) => p.score !== null).length;
    return (
      <div className="flex flex-col gap-2">
        {validCount === 0 ? (
          <div className="bg-surface-elevated border-border-subtle flex h-36 flex-col items-center justify-center rounded-[var(--radius-sm)] border p-4 text-center text-xs">
            <p className="text-text-primary font-medium">No valid scored days in window</p>
            <p className="text-text-muted mt-1 text-[11px]">
              Unlogged days stay blank rather than defaulting to zero.
            </p>
          </div>
        ) : (
          <div className="h-40 w-full">
            <ResponsiveContainer width="100%" height="100%" minWidth={0} minHeight={160}>
              <LineChart data={chartData} margin={{ top: 8, right: 8, bottom: 0, left: -24 }}>
                <CartesianGrid stroke="#1f2631" strokeDasharray="3 3" vertical={false} />
                <XAxis
                  dataKey="date"
                  tick={{ fill: '#6e7b8f', fontSize: 10 }}
                  axisLine={{ stroke: '#252d3a' }}
                  tickLine={false}
                  minTickGap={16}
                />
                <YAxis
                  domain={[0, 100]}
                  tick={{ fill: '#6e7b8f', fontSize: 10 }}
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#181e27',
                    borderColor: '#252d3a',
                    borderRadius: 8,
                    fontSize: 11,
                    color: '#f3f5f8',
                  }}
                />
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
              </LineChart>
            </ResponsiveContainer>
          </div>
        )}
        <div className="flex items-center justify-between text-[11px]">
          <span className="text-text-muted metric-value">{validCount} valid days</span>
          <Link
            to="/analytics?tab=trends"
            className="text-accent-hover hover:text-text-primary inline-flex items-center gap-1 font-medium"
          >
            Open Analytics
            <ArrowRight className="h-3 w-3" aria-hidden="true" />
          </Link>
        </div>
      </div>
    );
  }

  // daily_notes
  const todayRef = data.today_reflection ?? null;
  return (
    <div className="flex flex-col gap-3 text-xs">
      <div className="bg-surface-elevated border-border-subtle flex flex-wrap items-center justify-between gap-2 rounded-[var(--radius-sm)] border px-3 py-2">
        <div>
          <p className="text-text-primary font-medium">Today&apos;s Reflection</p>
          <p className="text-text-muted text-[11px]">
            {todayRef?.exists
              ? `${todayRef.mood_rating ? `Mood ${todayRef.mood_rating}/5 · ` : ''}${todayRef.energy_rating ? `Energy ${todayRef.energy_rating}/5 · ` : ''}${todayRef.honesty_check_completed ? 'Honesty check complete' : 'Saved'}`
              : 'Not written yet today.'}
          </p>
        </div>
        <Link
          to={`/daily/${data.today}#reflection`}
          className="text-accent-hover hover:text-text-primary inline-flex items-center gap-1 text-[11px] font-medium"
        >
          {todayRef?.exists ? 'Edit Reflection' : 'Write Reflection'}
          <ArrowRight className="h-3 w-3" aria-hidden="true" />
        </Link>
      </div>

      {data.recent_notes.length === 0 ? (
        <p className="text-text-muted text-xs">
          No overall calendar notes yet. Click any day on the Calendar to add a mark or note.
        </p>
      ) : (
        <ul className="divide-border-subtle divide-y">
          {data.recent_notes.map((n) => (
            <li key={n.record_date} className="flex flex-col gap-0.5 py-2">
              <div className="flex items-center justify-between gap-2">
                <Link
                  to={`/daily/${n.record_date}`}
                  className="metric-value text-accent-hover hover:text-text-primary font-medium"
                >
                  {n.record_date}
                </Link>
                <Badge tone="neutral">{n.status_label}</Badge>
              </div>
              <p className="text-text-secondary line-clamp-2 text-[11px]">{n.notes}</p>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
