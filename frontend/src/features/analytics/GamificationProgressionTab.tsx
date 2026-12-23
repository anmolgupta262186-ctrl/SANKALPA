import { useState } from 'react';
import { Award, Flame, RefreshCw, ShieldCheck } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, Tooltip, XAxis, YAxis } from 'recharts';
import { ChartCard } from '../../components/ChartCard';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { Select } from '../../components/ui/Select';
import type {
  AchievementCategory,
  AchievementsCatalogRead,
  GamificationEventType,
  GamificationHistoryRead,
  GamificationProfileRead,
} from '../../lib/platformTypes';

interface GamificationProgressionTabProps {
  profile: GamificationProfileRead;
  achievements: AchievementsCatalogRead;
  history: GamificationHistoryRead;
  historyFilter: GamificationEventType | 'all';
  syncing: boolean;
  onSync: () => void;
  onHistoryFilterChange: (next: GamificationEventType | 'all') => void;
}

const TOOLTIP_STYLE = {
  backgroundColor: '#181e27',
  borderColor: '#252d3a',
  borderRadius: 8,
  fontSize: 11,
  color: '#f3f5f8',
};

export function GamificationProgressionTab({
  profile,
  achievements,
  history,
  historyFilter,
  syncing,
  onSync,
  onHistoryFilterChange,
}: GamificationProgressionTabProps) {
  const [catFilter, setCatFilter] = useState<AchievementCategory | 'all'>('all');

  const xpData = profile.daily_xp_30d.map((p) => ({
    date: p.record_date.slice(5),
    xp: p.xp,
  }));

  const filteredAch =
    catFilter === 'all'
      ? achievements.items
      : achievements.items.filter((a) => a.category === catFilter);

  return (
    <div className="flex flex-col gap-5">
      {!profile.gamification_enabled && (
        <div
          role="status"
          className="bg-surface-elevated border-border-strong rounded-[var(--radius-md)] border px-4 py-3 text-xs text-text-secondary"
        >
          Gamification is currently <strong className="text-text-primary">paused</strong> in
          Settings. Historical XP and unlocked achievements remain preserved; re-enable anytime to
          resume earning rewards.
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <Card className="flex flex-col gap-3 p-5 lg:col-span-7">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <p className="text-text-muted text-[11px] uppercase tracking-wider">Progression</p>
              <div className="mt-1 flex items-baseline gap-3">
                <span className="metric-value text-text-primary text-3xl font-semibold">
                  Level {profile.level}
                </span>
                <span className="metric-value text-accent-hover text-sm font-medium">
                  {profile.total_xp.toLocaleString()} XP total
                </span>
              </div>
              <p className="text-text-muted mt-1 text-xs">
                Decoupled from Daily Performance Score. Never rewards unlogged days or duplicate
                edits.
              </p>
            </div>
            <Button variant="secondary" size="sm" isLoading={syncing} onClick={onSync}>
              <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
              Sync History
            </Button>
          </div>
          <div className="flex flex-col gap-1.5">
            <div className="metric-value flex justify-between text-[11px] text-text-secondary">
              <span>
                {profile.current_level_xp} / {profile.xp_for_next_level} XP to Level{' '}
                {profile.level + 1}
              </span>
              <span>{profile.progress_pct}%</span>
            </div>
            <div
              className="bg-border-subtle h-2.5 w-full overflow-hidden rounded-full"
              role="progressbar"
              aria-label={`Level ${profile.level} XP progress`}
              aria-valuenow={Math.round(Number(profile.progress_pct))}
              aria-valuemin={0}
              aria-valuemax={100}
            >
              <div
                className="bg-accent h-full rounded-full transition-all duration-300"
                style={{ width: `${Math.min(100, Math.max(0, Number(profile.progress_pct)))}%` }}
              />
            </div>
          </div>
        </Card>

        <Card className="grid grid-cols-2 gap-3 p-5 lg:col-span-5">
          <div className="bg-surface-elevated border-border-subtle rounded-[var(--radius-sm)] border p-3">
            <p className="text-text-muted inline-flex items-center gap-1 text-[11px]">
              <Flame className="text-status-complete h-3.5 w-3.5" aria-hidden="true" />
              Current Streak
            </p>
            <p className="metric-value text-status-complete mt-1 text-xl font-semibold">
              {profile.current_streak_days}d
            </p>
            <p className="text-text-muted text-[10px]">
              Best: <span className="metric-value">{profile.longest_streak_days}d</span>
            </p>
          </div>
          <div className="bg-surface-elevated border-border-subtle rounded-[var(--radius-sm)] border p-3">
            <p className="text-text-muted inline-flex items-center gap-1 text-[11px]">
              <ShieldCheck className="text-accent-hover h-3.5 w-3.5" aria-hidden="true" />
              Grace Tokens
            </p>
            <p className="metric-value text-text-primary mt-1 text-xl font-semibold">
              {profile.grace_tokens_available}/1
            </p>
            <p className="text-text-muted text-[10px]">Exempt days bridge free</p>
          </div>
          <div className="bg-surface-elevated border-border-subtle rounded-[var(--radius-sm)] border p-3">
            <p className="text-text-muted inline-flex items-center gap-1 text-[11px]">
              <Award className="text-warning h-3.5 w-3.5" aria-hidden="true" />
              Achievements
            </p>
            <p className="metric-value text-text-primary mt-1 text-xl font-semibold">
              {profile.unlocked_achievements}/{profile.total_achievements}
            </p>
          </div>
          <div className="bg-surface-elevated border-border-subtle rounded-[var(--radius-sm)] border p-3">
            <p className="text-text-muted text-[11px]">Active / Valid</p>
            <p className="metric-value text-text-primary mt-1 text-xl font-semibold">
              {profile.active_days_total} / {profile.valid_score_days_total}
            </p>
          </div>
        </Card>
      </div>

      <ChartCard
        title="Daily XP Earned (Last 30 Days)"
        subtitle="Append-only idempotent reward ledger. Missing days earn 0 XP."
        height={200}
      >
        <BarChart data={xpData} margin={{ top: 8, right: 8, bottom: 0, left: -20 }}>
          <CartesianGrid stroke="#1f2631" strokeDasharray="3 3" vertical={false} />
          <XAxis
            dataKey="date"
            tick={{ fill: '#6e7b8f', fontSize: 10 }}
            axisLine={{ stroke: '#252d3a' }}
            tickLine={false}
            minTickGap={18}
          />
          <YAxis tick={{ fill: '#6e7b8f', fontSize: 10 }} axisLine={false} tickLine={false} />
          <Tooltip contentStyle={TOOLTIP_STYLE} />
          <Bar
            dataKey="xp"
            name="XP"
            fill="#6366f1"
            radius={[3, 3, 0, 0]}
            isAnimationActive={false}
          />
        </BarChart>
      </ChartCard>

      <Card className="flex flex-col gap-4 p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-text-primary text-sm font-semibold">
              Achievements, Milestones & Streak Rewards
            </h3>
            <p className="text-text-muted text-[11px]">
              {achievements.unlocked_count} of {achievements.total_count} unlocked
            </p>
          </div>
          <Select
            aria-label="Filter reward category"
            value={catFilter}
            onChange={(e) => setCatFilter(e.target.value as AchievementCategory | 'all')}
          >
            <option value="all">All categories</option>
            <option value="achievement">Achievements</option>
            <option value="milestone_bonus">Milestones</option>
            <option value="streak_bonus">Streak Tiers</option>
          </Select>
        </div>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {filteredAch.map((item) => (
            <div
              key={item.code}
              className={`flex flex-col gap-2 rounded-[var(--radius-sm)] border p-3 text-xs ${
                item.unlocked
                  ? 'bg-accent-soft/40 border-accent/40'
                  : 'bg-surface-elevated border-border-subtle'
              }`}
            >
              <div className="flex items-start justify-between gap-2">
                <p className="text-text-primary font-semibold">{item.title}</p>
                <Badge tone={item.unlocked ? 'elite' : 'neutral'}>+{item.xp_reward} XP</Badge>
              </div>
              <p className="text-text-secondary text-[11px]">{item.description}</p>
              <div className="bg-border-subtle h-1.5 w-full overflow-hidden rounded-full">
                <div
                  className={
                    item.unlocked
                      ? 'bg-status-complete h-full rounded-full'
                      : 'bg-accent h-full rounded-full'
                  }
                  style={{ width: `${Math.min(100, Number(item.progress_pct))}%` }}
                />
              </div>
              <div className="metric-value flex justify-between text-[10px] text-text-muted">
                <span>
                  {item.progress_current}/{item.progress_target}
                </span>
                <span>
                  {item.unlocked && item.unlocked_at_date
                    ? `Unlocked ${item.unlocked_at_date}`
                    : `${item.progress_pct}%`}
                </span>
              </div>
            </div>
          ))}
        </div>
      </Card>

      <Card className="flex flex-col gap-3 p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-text-primary text-sm font-semibold">Auditable XP Ledger</h3>
            <p className="text-text-muted text-[11px]">
              {history.total_count} immutable reward event(s)
            </p>
          </div>
          <Select
            aria-label="Filter XP event type"
            value={historyFilter}
            onChange={(e) => onHistoryFilterChange(e.target.value as GamificationEventType | 'all')}
          >
            <option value="all">All events</option>
            <option value="daily_xp">Daily XP</option>
            <option value="streak_bonus">Streak Bonus</option>
            <option value="milestone_bonus">Milestone</option>
            <option value="achievement">Achievement</option>
          </Select>
        </div>

        {history.items.length === 0 ? (
          <p className="text-text-muted py-4 text-center text-xs">
            No XP events recorded yet. Log standard tracker entries or reflections to earn XP.
          </p>
        ) : (
          <ul className="divide-border-subtle divide-y text-xs">
            {history.items.map((ev) => (
              <li key={ev.id} className="flex items-center justify-between gap-3 py-2.5">
                <div className="min-w-0">
                  <p className="text-text-primary truncate font-medium">{ev.title ?? ev.code}</p>
                  <p className="text-text-muted metric-value text-[10px]">
                    {ev.record_date} · {ev.event_type} · {ev.code}
                  </p>
                </div>
                <Badge tone="elite">+{ev.xp_delta} XP</Badge>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}
