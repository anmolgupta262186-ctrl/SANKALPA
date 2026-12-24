import { useState } from 'react';
import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router';
import { AppShell } from '../src/app/layout/AppShell';
import { AuthProvider } from '../src/app/providers/AuthProvider';
import { APP_ROUTES } from '../src/app/routes';
import { AnalyticsPage } from '../src/features/analytics/AnalyticsPage';
import { DashboardPage } from '../src/features/dashboard/DashboardPage';
import { TrackerScoringConfigEditor } from '../src/features/scoring/TrackerScoringConfigEditor';
import { SettingsPage } from '../src/features/settings/SettingsPage';
import { apiClient, type SettingsRead } from '../src/lib/apiClient';
import type {
  AchievementsCatalogRead,
  AnalyticsBreakdownRead,
  AnalyticsCompareRead,
  AnalyticsCorrelationsRead,
  AnalyticsOverviewRead,
  AnalyticsTrendsRead,
  DashboardTodayRead,
  GamificationHistoryRead,
  GamificationProfileRead,
  TrackerRead,
} from '../src/lib/platformTypes';

const MOCK_OVERVIEW: AnalyticsOverviewRead = {
  from_date: '2026-11-24',
  to_date: '2026-12-23',
  timezone: 'Asia/Kolkata',
  week_start_day: 1,
  include_archived: false,
  standard_tracker_count: 2,
  avg_score: '84.50',
  score_stddev: '5.20',
  best_score: '92.00',
  best_score_date: '2026-12-20',
  coverage_pct: '80.00',
  completion_rate_pct: '90.00',
  consistency_index_14d: '86.00',
  avg_output_quality_index: null,
  current_streak_days: 6,
  longest_streak_days: 10,
  total_entries: 42,
  day_states: {
    total_days: 30,
    logged_days: 20,
    complete_days: 18,
    partial_days: 2,
    missed_days: 0,
    exempt_days: 3,
    unlogged_days: 7,
    not_scheduled_days: 0,
    valid_score_days: 18,
    insufficient_coverage_days: 2,
  },
  weekday_consistency: [
    {
      weekday: 0,
      label: 'Mon',
      scheduled_days: 4,
      logged_days: 4,
      complete_days: 4,
      exempt_days: 0,
      coverage_pct: '100.00',
      completion_rate_pct: '100.00',
      avg_score: '88.00',
    },
  ],
  reflections: {
    daily_count: 10,
    weekly_count: 2,
    monthly_count: 1,
    honesty_checks_completed: 6,
    avg_mood: '4.10',
    avg_energy: '3.90',
  },
  daily_scores: [
    {
      record_date: '2026-12-20',
      total_score: '92.00',
      coverage_pct: '100.00',
      is_valid_day: true,
      is_exempt: false,
      logged_count: 2,
      scheduled_count: 2,
      formula_version: 'v2.0.0',
    },
  ],
};

const MOCK_TRENDS: AnalyticsTrendsRead = {
  from_date: '2026-11-24',
  to_date: '2026-12-23',
  granularity: 'daily',
  week_start_day: 1,
  timezone: 'Asia/Kolkata',
  scope: 'overall',
  scope_id: null,
  scope_name: null,
  metric_unit: null,
  metric_aggregation_mode: null,
  include_archived: false,
  buckets: [
    {
      bucket_key: '2026-12-20',
      start_date: '2026-12-20',
      end_date: '2026-12-20',
      total_days: 1,
      scheduled_days: 1,
      logged_days: 1,
      complete_days: 1,
      partial_days: 0,
      missed_days: 0,
      exempt_days: 0,
      unlogged_days: 0,
      not_scheduled_days: 0,
      valid_score_days: 1,
      insufficient_coverage_days: 0,
      entry_count: 2,
      avg_score: '92.00',
      coverage_pct: '100.00',
      completion_rate_pct: '100.00',
      has_data: true,
      is_explicit_zero: false,
      formula_version: 'v2.0.0',
    },
  ],
};

const MOCK_BREAKDOWN: AnalyticsBreakdownRead = {
  from_date: '2026-11-24',
  to_date: '2026-12-23',
  timezone: 'Asia/Kolkata',
  include_archived: false,
  workspaces: [
    {
      group_id: 'ws-1',
      name: 'Core',
      color_token: 'indigo',
      tracker_count: 1,
      scheduled_tracker_days: 30,
      logged_tracker_days: 20,
      complete_tracker_days: 18,
      partial_tracker_days: 2,
      missed_tracker_days: 0,
      exempt_tracker_days: 0,
      total_entries: 20,
      coverage_pct: '66.67',
      completion_rate_pct: '90.00',
      avg_score: '84.50',
    },
  ],
  categories: [],
  trackers: [
    {
      tracker_id: 't-1',
      name: 'Deep Study',
      icon: 'activity',
      color_token: 'indigo',
      workspace_id: 'ws-1',
      workspace_name: 'Core',
      category_id: null,
      category_name: 'Uncategorized',
      tracking_mode: 'manual_input',
      entry_mode: 'single_daily',
      is_archived: false,
      scoring_enabled: true,
      primary_field_key: 'minutes',
      primary_field_type: 'number',
      primary_unit: 'min',
      aggregation_mode: 'sum',
      scheduled_days: 30,
      logged_days: 20,
      complete_days: 18,
      partial_days: 2,
      missed_days: 0,
      exempt_days: 0,
      unlogged_days: 10,
      not_scheduled_days: 0,
      total_entries: 20,
      coverage_pct: '66.67',
      completion_rate_pct: '90.00',
      metric_value: '2400.00',
      is_explicit_zero: false,
      avg_rating: null,
      avg_score: '84.50',
      current_streak_days: 6,
      longest_streak_days: 10,
    },
  ],
};

const MOCK_COMPARE: AnalyticsCompareRead = {
  scope: 'overall',
  timezone: 'Asia/Kolkata',
  period_a: {
    from_date: '2026-12-10',
    to_date: '2026-12-16',
    total_days: 7,
    logged_days: 5,
    complete_days: 4,
    exempt_days: 0,
    valid_score_days: 5,
    total_entries: 10,
    avg_score: '72.00',
    coverage_pct: '71.43',
    completion_rate_pct: '80.00',
  },
  period_b: {
    from_date: '2026-12-17',
    to_date: '2026-12-23',
    total_days: 7,
    logged_days: 6,
    complete_days: 6,
    exempt_days: 0,
    valid_score_days: 6,
    total_entries: 14,
    avg_score: '85.00',
    coverage_pct: '85.71',
    completion_rate_pct: '100.00',
  },
  deltas: [
    {
      metric_key: 'avg_score',
      label: 'Average Score',
      unit: null,
      period_a: '72.00',
      period_b: '85.00',
      delta: '13.00',
      pct_change: '18.06',
      direction: 'up',
    },
  ],
  tracker_deltas: [],
};

const MOCK_CORR: AnalyticsCorrelationsRead = {
  from_date: '2026-11-24',
  to_date: '2026-12-23',
  timezone: 'Asia/Kolkata',
  min_required_samples: 14,
  causation_disclaimer:
    'Correlation measures linear association only and does not imply causation.',
  available_series: [
    {
      key: 'overall:daily_score',
      label: 'Daily Performance Score',
      kind: 'overall',
      unit: 'pts',
      tracker_id: null,
    },
    {
      key: 'reflection:mood_rating',
      label: 'Reflection Mood (1–5)',
      kind: 'reflection',
      unit: '1-5',
      tracker_id: null,
    },
  ],
  selected: {
    series_x_key: 'reflection:mood_rating',
    series_x_label: 'Reflection Mood (1–5)',
    series_x_unit: '1-5',
    series_y_key: 'overall:daily_score',
    series_y_label: 'Daily Performance Score',
    series_y_unit: 'pts',
    status: 'insufficient_data',
    sample_size: 9,
    min_required: 14,
    date_from: '2026-12-10',
    date_to: '2026-12-18',
    pearson_r: null,
    strength: 'insufficient',
    direction: 'none',
    message: 'Insufficient paired observations (9/14).',
    causation_disclaimer:
      'Correlation measures linear association only and does not imply causation.',
    points: [],
  },
  discovered: [],
};

const MOCK_PROFILE: GamificationProfileRead = {
  gamification_enabled: false,
  total_xp: 450,
  level: 3,
  current_level_xp: 67,
  xp_for_next_level: 520,
  progress_pct: '12.88',
  current_streak_days: 6,
  longest_streak_days: 10,
  grace_tokens_available: 1,
  grace_days_used_last_7d: 0,
  active_days_total: 12,
  valid_score_days_total: 8,
  reflections_total: 5,
  unlocked_achievements: 3,
  total_achievements: 10,
  daily_xp_30d: [{ record_date: '2026-12-20', xp: 85 }],
  recent_events: [],
};

const MOCK_ACH: AchievementsCatalogRead = {
  unlocked_count: 1,
  total_count: 1,
  items: [
    {
      code: 'ach:first_step',
      category: 'achievement',
      title: 'First Step',
      description: 'Log your first standard tracker entry.',
      xp_reward: 20,
      unlocked: true,
      unlocked_at_date: '2026-12-10',
      unlocked_at_utc: '2026-12-10T10:00:00Z',
      progress_current: 1,
      progress_target: 1,
      progress_pct: '100.00',
    },
  ],
};

const MOCK_HIST: GamificationHistoryRead = {
  total_count: 1,
  limit: 50,
  offset: 0,
  items: [
    {
      id: 'ev-1',
      record_date: '2026-12-20',
      event_type: 'daily_xp',
      code: 'daily_log:2026-12-20',
      title: 'Daily Activity Logged',
      xp_delta: 10,
      metadata_json: null,
      created_at_utc: '2026-12-20T10:00:00Z',
    },
  ],
};

const BASE_TRACKER: TrackerRead = {
  id: 'trk-save',
  user_id: 'u-1',
  workspace_id: null,
  category_id: null,
  template_key: null,
  name: 'Focus Study',
  description: null,
  icon: 'activity',
  color_token: 'indigo',
  entry_mode: 'single_daily',
  tracking_mode: 'manual_input',
  target_config_json: null,
  schedule_json: { type: 'daily' },
  status_config_json: {},
  show_in_calendar: true,
  visibility: 'standard',
  rating_enabled: false,
  rating_config_json: null,
  scoring_enabled: false,
  scoring_weight: '10.00',
  scoring_rule_type: 'threshold_linear',
  scoring_config_json: { field_key: 'minutes', target: '60' },
  connector_key: null,
  sort_order: 0,
  is_archived: false,
  archived_at_utc: null,
  entry_count: 0,
  created_at_utc: '2026-12-23T00:00:00Z',
  updated_at_utc: '2026-12-23T00:00:00Z',
  version: 1,
  fields: [
    {
      id: 'f-1',
      user_id: 'u-1',
      tracker_id: 'trk-save',
      field_key: 'minutes',
      label: 'Minutes',
      field_type: 'number',
      unit: 'min',
      is_required: true,
      is_primary_metric: true,
      aggregation_mode: 'sum',
      default_value_json: null,
      validation_json: {},
      sort_order: 0,
      is_archived: false,
      created_at_utc: '2026-12-23T00:00:00Z',
      updated_at_utc: '2026-12-23T00:00:00Z',
      version: 1,
    },
  ],
};

afterEach(() => {
  vi.restoreAllMocks();
});

describe('M5 Analytics & Progression UI', () => {
  it('switches across all 6 Analytics tabs including insufficient correlation and paused progression', async () => {
    const user = userEvent.setup();
    vi.spyOn(apiClient, 'getAnalyticsOverview').mockResolvedValue(MOCK_OVERVIEW);
    vi.spyOn(apiClient, 'getAnalyticsTrends').mockResolvedValue(MOCK_TRENDS);
    vi.spyOn(apiClient, 'getAnalyticsBreakdown').mockResolvedValue(MOCK_BREAKDOWN);
    vi.spyOn(apiClient, 'getAnalyticsCompare').mockResolvedValue(MOCK_COMPARE);
    vi.spyOn(apiClient, 'getAnalyticsCorrelations').mockResolvedValue(MOCK_CORR);
    vi.spyOn(apiClient, 'getGamificationProfile').mockResolvedValue(MOCK_PROFILE);
    vi.spyOn(apiClient, 'getGamificationAchievements').mockResolvedValue(MOCK_ACH);
    vi.spyOn(apiClient, 'getGamificationHistory').mockResolvedValue(MOCK_HIST);
    const syncSpy = vi.spyOn(apiClient, 'syncGamificationRewards').mockResolvedValue({
      gamification_enabled: false,
      newly_granted_count: 0,
      newly_granted_xp: 0,
      newly_granted_codes: [],
      profile: MOCK_PROFILE,
    });

    render(
      <MemoryRouter initialEntries={['/analytics']}>
        <AnalyticsPage />
      </MemoryRouter>,
    );

    expect(await screen.findByText('84.50')).toBeInTheDocument();
    expect(screen.getByText('Day State Distribution')).toBeInTheDocument();

    await user.click(screen.getByRole('tab', { name: 'Trends' }));
    expect(await screen.findByLabelText('Granularity')).toBeInTheDocument();

    await user.click(screen.getByRole('tab', { name: 'Breakdown' }));
    expect(await screen.findByText('Deep Study')).toBeInTheDocument();
    expect(screen.getByText('2400.00 min')).toBeInTheDocument();

    await user.click(screen.getByRole('tab', { name: 'Compare' }));
    expect(await screen.findByText('85.00')).toBeInTheDocument();
    expect(screen.getByText('+13.00')).toBeInTheDocument();

    await user.click(screen.getByRole('tab', { name: 'Correlations' }));
    expect(await screen.findByText('Correlation ≠ Causation')).toBeInTheDocument();
    expect(screen.getByText('Insufficient data (9/14)')).toBeInTheDocument();

    await user.click(screen.getByRole('tab', { name: 'Progression & XP' }));
    expect(await screen.findByText('Level 3')).toBeInTheDocument();
    expect(screen.getByText(/paused/i)).toBeInTheDocument();
    expect(screen.getByText('First Step')).toBeInTheDocument();
    expect(screen.getByText('Daily Activity Logged')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Sync History' }));
    await waitFor(() => {
      expect(syncSpy).toHaveBeenCalledTimes(1);
    });
  });

  it('renders live streak_xp and analytics_trend dashboard widgets', async () => {
    const mockDash: DashboardTodayRead = {
      today: '2026-12-23',
      timezone: 'Asia/Kolkata',
      week_start_day: 1,
      widgets: [
        {
          id: 'w-xp',
          user_id: 'u1',
          widget_type: 'streak_xp',
          title_override: null,
          config_json: {},
          is_pinned: false,
          size: 'sm',
          sort_order: 0,
          created_at_utc: '',
          updated_at_utc: '',
          version: 1,
        },
        {
          id: 'w-tr',
          user_id: 'u1',
          widget_type: 'analytics_trend',
          title_override: null,
          config_json: { window: '30d' },
          is_pinned: false,
          size: 'md',
          sort_order: 1,
          created_at_utc: '',
          updated_at_utc: '',
          version: 1,
        },
      ],
      today_summary: {
        total_standard_trackers: 1,
        scheduled_today: 1,
        logged_today: 1,
        complete_today: 1,
        partial_today: 0,
        missed_today: 0,
        unlogged_today: 0,
        total_entries_today: 1,
        overall_mark: null,
        flags: null,
      },
      tracker_snapshots: {},
      workspace_snapshots: {},
      overall_streak: {
        current_active_streak_days: 6,
        active_days_last_30d: 18,
        total_entries_last_30d: 24,
      },
      recent_heatmap: [],
      tracker_heatmaps: {},
      recent_notes: [],
      gamification: {
        gamification_enabled: true,
        level: 4,
        total_xp: 900,
        current_level_xp: 120,
        xp_for_next_level: 800,
        progress_pct: '15.00',
        unlocked_achievements: 5,
        total_achievements: 10,
        grace_tokens_available: 1,
        longest_streak_days: 12,
      },
      analytics_trend_30d: [],
    };
    vi.spyOn(apiClient, 'getDashboardToday').mockResolvedValue(mockDash);

    render(
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>,
    );

    expect(await screen.findByText('Lv 4')).toBeInTheDocument();
    expect(screen.getByText('900 XP')).toBeInTheDocument();
    expect(screen.getByText('5/10 badges')).toBeInTheDocument();
    expect(screen.getByText('Score Trend (30d)')).toBeInTheDocument();
    expect(screen.getByText('No valid scored days in window')).toBeInTheDocument();
    // M4 polish regression #1: outdated M4 subtitle is gone
    expect(screen.queryByText(/arrives in Milestone M4/i)).not.toBeInTheDocument();
  });

  it('persists gamification_enabled toggle in SettingsPage', async () => {
    const user = userEvent.setup();
    const initial: SettingsRead = {
      user_id: 'u1',
      display_name: 'Owner',
      email: 'owner@example.com',
      timezone: 'Asia/Kolkata',
      currency: 'INR',
      week_start_day: 1,
      targets_json: {
        study_productivity: { study_target_minutes: 240, deep_work_ratio_target: 0.7 },
        digital_discipline: {
          distracting_daily_limit_min: 60,
          distracting_hard_cap_min: 180,
          late_night_limit_min: 10,
        },
        nutrition: {
          calories_target: 2200,
          calories_tolerance_pct: 0.1,
          protein_target_g: 120,
          water_target_ml: 3000,
          junk_meals_max: 1,
        },
        fitness_activity: { workout_target_minutes: 45, steps_target: 8000 },
        sleep_recovery: {
          sleep_target_minutes: 480,
          sleep_min_full_minutes: 420,
          sleep_max_full_minutes: 540,
          target_bedtime_local: '23:30',
          bedtime_tolerance_min: 45,
        },
        personal_habits: { core_habit_weight: 1.5 },
        financial_discipline: { daily_spend_target: '300.00' },
        goal_completion: { max_pinned_daily_goals: 5 },
        time_management: { morning_plan_cutoff_local: '11:00', max_distractions_per_hour: 2 },
        self_discipline_consistency: { min_valid_categories: 5 },
      },
      active_formula_version: 'v2.0.0',
      scoring_missing_policy: 'normalize_active',
      scoring_min_coverage_pct: '50.00',
      gamification_enabled: true,
      hide_private_mode: false,
      vault_enabled: false,
      vault_autolock_seconds: 300,
      vault_include_restraint_signal: false,
      updated_at_utc: '2026-12-23T00:00:00Z',
      version: 1,
    };
    vi.spyOn(apiClient, 'getSettings').mockResolvedValue(initial);
    const updSpy = vi
      .spyOn(apiClient, 'updateSettings')
      .mockResolvedValue({ ...initial, gamification_enabled: false, version: 2 });

    render(
      <MemoryRouter>
        <AuthProvider>
          <SettingsPage />
        </AuthProvider>
      </MemoryRouter>,
    );

    const toggle = await screen.findByRole('checkbox', {
      name: /Enable XP, Levels & Achievements/i,
    });
    expect(toggle).toBeChecked();
    await user.click(toggle);
    await user.click(screen.getByRole('button', { name: 'Save Changes' }));
    await waitFor(() => {
      expect(updSpy).toHaveBeenCalledTimes(1);
    });
    expect(updSpy.mock.calls[0]?.[0].gamification_enabled).toBe(false);
  });
});

describe('M4 UI Polish Regression Fixes', () => {
  it('shows M5 (not M2) in Sidebar footer both expanded and collapsed', async () => {
    const user = userEvent.setup();
    vi.spyOn(apiClient, 'listWorkspaces').mockResolvedValue([]);
    vi.spyOn(apiClient, 'listTrackers').mockResolvedValue([]);
    vi.spyOn(apiClient, 'getSettings').mockRejectedValue(new Error('skip'));

    render(
      <MemoryRouter initialEntries={['/']}>
        <Routes>
          <Route element={<AppShell userDisplayName="Owner" />}>
            {APP_ROUTES.map((r) => (
              <Route key={r.path} path={r.path} element={<div>{r.label}</div>} />
            ))}
          </Route>
        </Routes>
      </MemoryRouter>,
    );

    const sidebar = screen.getByRole('complementary', { name: 'Primary navigation' });
    expect(within(sidebar).getByText('v1.0.0')).toBeInTheDocument();
    expect(within(sidebar).queryByText('M2')).not.toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Collapse sidebar' }));
    expect(within(sidebar).getByText('v1.0')).toBeInTheDocument();
    expect(within(sidebar).queryByText('M2')).not.toBeInTheDocument();
  });

  it('keeps Saved badge visible in TrackerScoringConfigEditor after save and version bump reload', async () => {
    const user = userEvent.setup();
    vi.spyOn(apiClient, 'updateTracker').mockResolvedValue({
      ...BASE_TRACKER,
      scoring_enabled: true,
      version: 2,
    });

    function Wrapper() {
      const [tracker, setTracker] = useState<TrackerRead>(BASE_TRACKER);
      return (
        <TrackerScoringConfigEditor
          key={tracker.id}
          tracker={tracker}
          onSaved={(updated) => setTracker(updated)}
        />
      );
    }

    render(<Wrapper />);
    expect(screen.queryByText('Saved')).not.toBeInTheDocument();

    await user.click(screen.getByRole('checkbox', { name: /Opt this tracker into Overall/i }));
    await user.click(screen.getByRole('button', { name: 'Save Scoring Rule' }));
    expect(await screen.findByText('Saved')).toBeInTheDocument();

    // Clears Saved badge when user makes another edit
    await user.type(screen.getByLabelText('Relative Weight'), '5');
    expect(screen.queryByText('Saved')).not.toBeInTheDocument();
  });
});
