export type EntryMode = 'single_daily' | 'multi_entry';
export type TrackingMode = 'manual_input' | 'yes_no';
export type Visibility = 'standard' | 'private';
export type FieldType =
  | 'boolean'
  | 'number'
  | 'duration'
  | 'rating'
  | 'checklist'
  | 'text'
  | 'select'
  | 'multi_select'
  | 'currency'
  | 'time_of_day';
export type AggregationMode = 'sum' | 'avg' | 'latest' | 'max' | 'min' | 'count';
export type EntrySource = 'manual' | 'timer' | 'telemetry' | 'import';
export type ScoringRuleType =
  | 'binary'
  | 'threshold_linear'
  | 'cap_decay'
  | 'target_band'
  | 'scale_linear'
  | 'checklist_ratio'
  | 'range_tiers'
  | 'composite_weighted';
export type PresetStatusKind = 'complete' | 'partial' | 'missed' | 'neutral';
export type SummaryStatusKind = PresetStatusKind | 'unlogged';
export type AggregationPeriod = 'daily' | 'weekly' | 'monthly' | 'custom';
export type WidgetSize = 'sm' | 'md' | 'lg';
export type WidgetType =
  | 'score_ring'
  | 'calendar_heatmap'
  | 'tracker_kpi'
  | 'tracker_quick_log'
  | 'workspace_summary'
  | 'streak_xp'
  | 'daily_notes'
  | 'analytics_trend';

export const ALLOWED_ICONS = [
  'activity',
  'award',
  'book-open',
  'brain',
  'briefcase',
  'calendar',
  'check-square',
  'clock',
  'code',
  'compass',
  'droplets',
  'dumbbell',
  'flame',
  'folder',
  'heart',
  'home',
  'layers',
  'leaf',
  'list-checks',
  'moon',
  'music',
  'notebook',
  'sparkles',
  'smartphone',
  'star',
  'sun',
  'tag',
  'target',
  'timer',
  'trending-up',
  'trophy',
  'utensils',
  'wallet',
  'zap',
] as const;

export const ALLOWED_COLOR_TOKENS = [
  { key: 'indigo', hex: '#6366f1', label: 'Indigo' },
  { key: 'emerald', hex: '#10b981', label: 'Emerald' },
  { key: 'amber', hex: '#f59e0b', label: 'Amber' },
  { key: 'rose', hex: '#f43f5e', label: 'Rose' },
  { key: 'sky', hex: '#38bdf8', label: 'Sky' },
  { key: 'violet', hex: '#8b5cf6', label: 'Violet' },
  { key: 'teal', hex: '#14b8a6', label: 'Teal' },
  { key: 'slate', hex: '#64748b', label: 'Slate' },
] as const;

export function resolveColorHex(token: string): string {
  if (token.startsWith('#')) return token;
  const match = ALLOWED_COLOR_TOKENS.find((c) => c.key === token);
  return match?.hex ?? '#6366f1';
}

export interface RecoveryStatusResponse {
  email_recovery_enabled: boolean;
}

export interface ForgotPasswordResponse {
  message: string;
}

export interface ResetPasswordResponse {
  message: string;
}

export interface WorkspaceRead {
  id: string;
  user_id: string;
  slug: string;
  name: string;
  description: string | null;
  icon: string;
  color_token: string;
  sort_order: number;
  is_archived: boolean;
  tracker_count: number;
  created_at_utc: string;
  updated_at_utc: string;
  version: number;
}

export interface WorkspaceCreate {
  name: string;
  slug: string;
  description?: string | null;
  icon?: string;
  color_token?: string;
  sort_order?: number;
}

export interface WorkspaceUpdate {
  version: number;
  name?: string;
  slug?: string;
  description?: string | null;
  icon?: string;
  color_token?: string;
  sort_order?: number;
}

export interface CategoryRead {
  id: string;
  user_id: string;
  workspace_id: string;
  parent_category_id: string | null;
  name: string;
  icon: string;
  color_token: string;
  sort_order: number;
  is_archived: boolean;
  created_at_utc: string;
  updated_at_utc: string;
  version: number;
}

export interface CategoryCreate {
  name: string;
  parent_category_id?: string | null;
  icon?: string;
  color_token?: string;
  sort_order?: number;
}

export interface CategoryUpdate {
  version: number;
  name?: string;
  parent_category_id?: string | null;
  icon?: string;
  color_token?: string;
  sort_order?: number;
}

export interface TrackerFieldCreate {
  field_key: string;
  label: string;
  field_type: FieldType;
  unit?: string | null;
  is_required?: boolean;
  is_primary_metric?: boolean;
  aggregation_mode?: AggregationMode;
  default_value_json?: unknown;
  validation_json?: Record<string, unknown>;
  sort_order?: number;
}

export interface TrackerFieldRead extends TrackerFieldCreate {
  id: string;
  user_id: string;
  tracker_id: string;
  unit: string | null;
  is_required: boolean;
  is_primary_metric: boolean;
  aggregation_mode: AggregationMode;
  validation_json: Record<string, unknown>;
  sort_order: number;
  is_archived: boolean;
  created_at_utc: string;
  updated_at_utc: string;
  version: number;
}

export interface TrackerFieldUpdate {
  version: number;
  field_key?: string;
  label?: string;
  field_type?: FieldType;
  unit?: string | null;
  is_required?: boolean;
  is_primary_metric?: boolean;
  aggregation_mode?: AggregationMode;
  default_value_json?: unknown;
  validation_json?: Record<string, unknown>;
  sort_order?: number;
}

export interface StatusConfigEntry {
  label: string;
  status_kind: SummaryStatusKind;
  color_token: string;
}

export interface RangeTier {
  min: string | null;
  min_inclusive: boolean;
  max: string | null;
  max_inclusive: boolean;
  rating: string;
  label: string;
  status_kind?: PresetStatusKind | null;
}

export interface TrackerRead {
  id: string;
  user_id: string;
  workspace_id: string | null;
  category_id: string | null;
  template_key: string | null;
  name: string;
  description: string | null;
  icon: string;
  color_token: string;
  entry_mode: EntryMode;
  tracking_mode: TrackingMode;
  target_config_json: Record<string, unknown> | null;
  schedule_json: Record<string, unknown>;
  status_config_json: Record<string, unknown>;
  show_in_calendar: boolean;
  visibility: Visibility;
  rating_enabled: boolean;
  rating_config_json: Record<string, unknown> | null;
  scoring_enabled: boolean;
  scoring_weight: string;
  scoring_rule_type: ScoringRuleType | null;
  scoring_config_json: Record<string, unknown> | null;
  connector_key: string | null;
  sort_order: number;
  is_archived: boolean;
  archived_at_utc: string | null;
  entry_count: number;
  created_at_utc: string;
  updated_at_utc: string;
  version: number;
  fields: TrackerFieldRead[];
}

export interface TrackerCreate {
  workspace_id?: string | null;
  category_id?: string | null;
  template_key?: string | null;
  name: string;
  description?: string | null;
  icon?: string;
  color_token?: string;
  entry_mode?: EntryMode;
  tracking_mode?: TrackingMode;
  target_config_json?: Record<string, unknown> | null;
  schedule_json?: Record<string, unknown>;
  status_config_json?: Record<string, unknown> | null;
  show_in_calendar?: boolean;
  visibility?: Visibility;
  rating_enabled?: boolean;
  rating_config_json?: Record<string, unknown> | null;
  scoring_enabled?: boolean;
  scoring_weight?: string;
  scoring_rule_type?: ScoringRuleType | null;
  scoring_config_json?: Record<string, unknown> | null;
  connector_key?: string | null;
  sort_order?: number;
  fields?: TrackerFieldCreate[];
  confirm_private_scoring?: boolean;
}

export interface TrackerUpdate {
  version: number;
  workspace_id?: string | null;
  category_id?: string | null;
  name?: string;
  description?: string | null;
  icon?: string;
  color_token?: string;
  entry_mode?: EntryMode;
  tracking_mode?: TrackingMode;
  target_config_json?: Record<string, unknown> | null;
  schedule_json?: Record<string, unknown>;
  status_config_json?: Record<string, unknown>;
  show_in_calendar?: boolean;
  visibility?: Visibility;
  rating_enabled?: boolean;
  rating_config_json?: Record<string, unknown> | null;
  scoring_enabled?: boolean;
  scoring_weight?: string;
  scoring_rule_type?: ScoringRuleType | null;
  scoring_config_json?: Record<string, unknown> | null;
  sort_order?: number;
  confirm_private_scoring?: boolean;
}

export interface TrackerEntryCreate {
  record_date?: string | null;
  occurred_at_utc?: string | null;
  values_json: Record<string, unknown>;
  status_override_key?: string | null;
  notes?: string | null;
  source?: EntrySource;
  client_entry_id?: string | null;
}

export interface TrackerEntryUpdate {
  version: number;
  record_date?: string | null;
  occurred_at_utc?: string | null;
  values_json?: Record<string, unknown> | null;
  status_override_key?: string | null;
  notes?: string | null;
}

export interface TrackerEntryRead {
  id: string;
  user_id: string;
  tracker_id: string;
  record_date: string;
  occurred_at_utc: string;
  values_json: Record<string, unknown>;
  primary_numeric_value: string | null;
  primary_boolean_value: boolean | null;
  target_snapshot_json: Record<string, unknown> | null;
  completion_ratio: string | null;
  computed_status_key: string;
  status_override_key: string | null;
  notes: string | null;
  source: EntrySource;
  client_entry_id: string | null;
  created_at_utc: string;
  updated_at_utc: string;
  version: number;
}

export interface PaginatedEntriesRead {
  items: TrackerEntryRead[];
  next_cursor: string | null;
}

export interface RatingPreviewRequest {
  rating_config_json: Record<string, unknown>;
  test_value?: unknown;
  unit?: string | null;
  field_type?: FieldType | null;
  tracking_mode?: TrackingMode;
  is_exempt?: boolean;
  entry_count?: number;
  achieved_count?: number | null;
}

export interface RatingPreviewResponse {
  valid: boolean;
  normalized_config: Record<string, unknown>;
  computed_rating: string | null;
  rating_scale_max: string | null;
  explanation: Record<string, unknown>;
}

export interface FieldAggregationStat {
  field_key: string;
  field_type: FieldType;
  mode: AggregationMode;
  unit_snapshot: string | null;
  has_entries: boolean;
  count: number;
  value: string | number | boolean | null;
  sum: string | null;
  avg: string | null;
  min: string | null;
  max: string | null;
  latest: unknown;
  achieved_count?: number;
  not_achieved_count?: number;
  achievement_rate?: string | null;
}

export interface AggregationBucketSummary {
  has_entries: boolean;
  entry_count: number;
  fields: Record<string, FieldAggregationStat>;
  yes_no_summary?: {
    count: number;
    achieved_count: number;
    not_achieved_count: number;
    achievement_rate: string | null;
  };
}

export interface AggregationPeriodBucket extends AggregationBucketSummary {
  period_key: string;
  start_date: string;
  end_date: string;
}

export interface AggregationGroupBucket extends AggregationBucketSummary {
  group_key: string | null;
  label: string;
  share_pct: string | null;
}

export interface TrackerAggregationsResponse {
  tracker_id: string;
  tracking_mode: TrackingMode;
  period: AggregationPeriod;
  from_date: string;
  to_date: string;
  week_start_day: number;
  totals: AggregationBucketSummary;
  buckets: AggregationPeriodBucket[];
  group_by_field_key: string | null;
  is_disjoint_partition: boolean;
  overlap_notice: string | null;
  groups: AggregationGroupBucket[] | null;
}

export interface TemplateRead {
  id: string;
  user_id: string | null;
  template_key: string;
  scope: 'system_starter' | 'user_custom';
  name: string;
  description: string | null;
  icon: string;
  suggested_workspace_name: string | null;
  definition_json: Record<string, unknown>;
  is_archived: boolean;
  created_at_utc: string;
  updated_at_utc: string;
  version: number;
}

export interface StatusPresetRead {
  id: string;
  user_id: string;
  status_key: string;
  label: string;
  status_kind: PresetStatusKind;
  color_token: string;
  sort_order: number;
  is_default: boolean;
  is_archived: boolean;
  created_at_utc: string;
  updated_at_utc: string;
  version: number;
}

export interface DayMarkRead {
  id: string;
  user_id: string;
  record_date: string;
  scope_type: 'overall' | 'tracker';
  tracker_id: string | null;
  preset_id: string | null;
  status_key: string;
  status_kind: PresetStatusKind;
  status_label_snapshot: string;
  color_token_snapshot: string;
  notes: string | null;
  created_at_utc: string;
  updated_at_utc: string;
  version: number;
}

export interface DayMarkUpsert {
  preset_id?: string | null;
  status_key?: string | null;
  status_kind?: PresetStatusKind | null;
  status_label?: string | null;
  color_token?: string | null;
  notes?: string | null;
  version?: number | null;
}

export interface DayEntrySnippet {
  id: string;
  tracker_id: string;
  record_date: string;
  occurred_at_utc: string;
  values_json: Record<string, unknown>;
  primary_numeric_value: string | null;
  primary_boolean_value: boolean | null;
  computed_status_key: string;
  status_override_key: string | null;
  notes: string | null;
  source: EntrySource;
  version: number;
}

export interface DailySummaryRead {
  id: string;
  user_id: string;
  tracker_id: string;
  tracker_name: string | null;
  tracker_icon: string | null;
  tracker_color_token: string | null;
  tracking_mode: TrackingMode | null;
  record_date: string;
  is_scheduled: boolean;
  is_exempt: boolean;
  entry_count: number;
  aggregated_value: string | null;
  field_aggregates_json: Record<string, FieldAggregationStat>;
  target_value: string | null;
  completion_ratio: string | null;
  status_key: string;
  status_label_snapshot: string;
  status_kind: SummaryStatusKind;
  status_source: string;
  status_color_token: string;
  computed_rating: string | null;
  rating_scale_max: string | null;
  rating_explanation_json: Record<string, unknown> | null;
  updated_at_utc: string;
  entries?: DayEntrySnippet[];
}

export interface DayFlagsRead {
  record_date: string;
  day_timezone: string;
  is_rest_day: boolean;
  is_sick_or_travel_day: boolean;
  zero_spend_confirmed: boolean;
  version: number;
}

export interface CalendarMonthDay {
  record_date: string;
  status_key: string;
  status_label: string;
  status_kind: SummaryStatusKind;
  status_source: string;
  status_color_token: string;
  entry_count?: number;
  aggregated_value?: string | null;
  logged_tracker_count: number;
  scheduled_tracker_count: number;
  has_manual_mark: boolean;
  has_notes: boolean;
  is_rest_day: boolean;
  is_sick_or_travel_day: boolean;
  zero_spend_confirmed: boolean;
  manual_mark: DayMarkRead | null;
  computed_rating: string | null;
  rating_scale_max: string | null;
}

export interface CalendarMonthRead {
  year: number;
  month: number;
  scope: 'overall' | 'tracker';
  tracker_id: string | null;
  today?: string | null;
  timezone?: string | null;
  week_start_day?: number;
  days: CalendarMonthDay[];
}

export interface CalendarHeatmapDay {
  record_date: string;
  status_key: string;
  status_label: string;
  status_kind: SummaryStatusKind;
  status_source: string;
  status_color_token: string;
  intensity: number;
  entry_count: number;
  logged_tracker_count: number;
  scheduled_tracker_count: number;
  has_manual_mark: boolean;
  has_notes: boolean;
  is_rest_day: boolean;
  is_sick_or_travel_day: boolean;
  computed_rating?: string | null;
  rating_scale_max?: string | null;
}

export interface HeatmapStats {
  active_days: number;
  complete_days: number;
  partial_days: number;
  missed_days: number;
  exempt_days: number;
  manual_mark_days: number;
  unlogged_days: number;
  total_entries: number;
}

export interface CalendarHeatmapRead {
  year: number;
  is_leap_year: boolean;
  total_days: number;
  week_start_day: number;
  timezone: string;
  today: string;
  scope: 'overall' | 'tracker';
  tracker_id: string | null;
  tracker_name: string | null;
  available_years: number[];
  stats: HeatmapStats;
  days: CalendarHeatmapDay[];
}

export interface CalendarWeekDayHeader {
  record_date: string;
  day_of_week: number;
  is_today: boolean;
  is_rest_day: boolean;
  is_sick_or_travel_day: boolean;
  overall_mark: DayMarkRead | null;
}

export interface CalendarWeekCell {
  record_date: string;
  is_scheduled: boolean;
  is_exempt: boolean;
  entry_count: number;
  aggregated_value: string | null;
  status_key: string;
  status_label: string;
  status_kind: SummaryStatusKind;
  status_source: string;
  status_color_token: string;
  has_manual_mark: boolean;
  has_notes: boolean;
  computed_rating: string | null;
  rating_scale_max: string | null;
}

export interface CalendarWeekTrackerRow {
  tracker_id: string;
  tracker_name: string;
  tracker_icon: string;
  tracker_color_token: string;
  tracking_mode: TrackingMode;
  entry_mode: EntryMode;
  workspace_id: string | null;
  workspace_name: string | null;
  is_archived: boolean;
  cells: CalendarWeekCell[];
  week_logged_days: number;
  week_complete_days: number;
  week_total_entries: number;
}

export interface CalendarWeekRead {
  start_date: string;
  end_date: string;
  today: string;
  timezone: string;
  days: CalendarWeekDayHeader[];
  rows: CalendarWeekTrackerRow[];
}

export interface DayInspectorSummariesRead {
  record_date: string;
  flags: DayFlagsRead | null;
  overall_mark: DayMarkRead | null;
  summaries: DailySummaryRead[];
}

export interface DashboardWidgetRead {
  id: string;
  user_id: string;
  widget_type: WidgetType;
  title_override: string | null;
  config_json: Record<string, unknown>;
  is_pinned: boolean;
  size: WidgetSize;
  sort_order: number;
  created_at_utc: string;
  updated_at_utc: string;
  version: number;
}

export interface WidgetCreate {
  widget_type: WidgetType;
  title_override?: string | null;
  config_json?: Record<string, unknown>;
  is_pinned?: boolean;
  size?: WidgetSize;
  sort_order?: number;
}

export interface WidgetUpdate {
  version: number;
  title_override?: string | null;
  config_json?: Record<string, unknown>;
  is_pinned?: boolean;
  size?: WidgetSize;
  sort_order?: number;
}

export interface DashboardTodaySummary {
  total_standard_trackers: number;
  scheduled_today: number;
  logged_today: number;
  complete_today: number;
  partial_today: number;
  missed_today: number;
  unlogged_today: number;
  total_entries_today: number;
  overall_mark: DayMarkRead | null;
  flags: DayFlagsRead | null;
}

export interface DashboardTrackerSnapshot {
  tracker_id: string;
  tracker_name: string;
  tracker_icon: string;
  tracker_color_token: string;
  tracking_mode: TrackingMode;
  entry_mode: EntryMode;
  primary_unit: string | null;
  today_status_kind: SummaryStatusKind;
  today_status_label: string;
  today_status_source: string;
  today_status_color_token: string;
  today_entry_count: number;
  today_aggregated_value: string | null;
  today_rating: string | null;
  today_rating_scale_max: string | null;
  logged_days_7d: number;
  complete_days_7d: number;
  logged_days_30d: number;
  complete_days_30d: number;
  current_streak_days: number;
}

export interface DashboardWorkspaceSnapshot {
  workspace_id: string;
  slug: string;
  name: string;
  color_token: string;
  icon: string;
  tracker_count: number;
  scheduled_today: number;
  logged_today: number;
  entries_last_7d: number;
}

export interface DashboardStreakSummary {
  current_active_streak_days: number;
  active_days_last_30d: number;
  total_entries_last_30d: number;
}

export interface DashboardRecentNote {
  record_date: string;
  status_label: string;
  status_kind: PresetStatusKind;
  color_token: string;
  notes: string;
}

export interface DashboardTodayRead {
  today: string;
  timezone: string;
  week_start_day: number;
  widgets: DashboardWidgetRead[];
  today_summary: DashboardTodaySummary;
  tracker_snapshots: Record<string, DashboardTrackerSnapshot>;
  workspace_snapshots: Record<string, DashboardWorkspaceSnapshot>;
  overall_streak: DashboardStreakSummary;
  recent_heatmap: CalendarHeatmapDay[];
  tracker_heatmaps: Record<string, CalendarHeatmapDay[]>;
  recent_notes: DashboardRecentNote[];
  today_score?: DailyScoreRead | null;
  today_reflection?: ReflectionSummaryRead | null;
  gamification?: GamificationDashboardSummary | null;
  analytics_trend_30d?: DashboardTrendPoint[];
}

// ---------- M4: Scoring v2.0.0 & Formula Versioning ----------

export type ScoringDataStatus = 'logged' | 'partial' | 'rest_exempt' | 'missing' | 'not_scheduled';

export interface FormulaVersionRead {
  version: string;
  name: string;
  description: string;
  rubric_definition_json: Record<string, unknown>;
  is_system: boolean;
  is_active: boolean;
  is_deprecated: boolean;
  released_at_utc: string;
}

export interface FormulaVersionCreate {
  version: string;
  name: string;
  description: string;
  rubric_definition_json: Record<string, unknown>;
  activate?: boolean;
}

export interface GroupScoreSummaryRead {
  group_id: string | null;
  group_name: string;
  score: string | null;
  coverage_pct: string;
  active_count: number;
  scheduled_count: number;
  is_valid: boolean;
}

export interface TrackerScoreSnapshotRead {
  id: string | null;
  tracker_id: string | null;
  tracker_name_snapshot: string;
  weight_snapshot: string;
  rule_type_snapshot: string;
  score: string | null;
  data_status: ScoringDataStatus;
  inputs_snapshot_json: Record<string, unknown>;
}

export interface DailyScoreRead {
  id: string | null;
  persisted: boolean;
  record_date: string;
  formula_version: string;
  total_score: string | null;
  coverage_pct: string;
  min_coverage_pct_snapshot: string;
  active_trackers_count: number;
  scheduled_scored_count: number;
  partial_count: number;
  opted_in_trackers_count: number;
  is_valid_day: boolean;
  output_quality_index: string | null;
  consistency_index_14d: string | null;
  missing_policy_used: string;
  config_snapshot_json: Record<string, unknown>;
  workspace_summaries: GroupScoreSummaryRead[];
  category_summaries: GroupScoreSummaryRead[];
  tracker_snapshots: TrackerScoreSnapshotRead[];
  is_current: boolean;
  computed_at_utc: string | null;
}

export interface RecalculateRequest {
  from_date: string;
  to_date: string;
  formula_version?: string | null;
}

export interface RecalculateResponse {
  from_date: string;
  to_date: string;
  formula_version: string;
  recalculated_dates: number;
  superseded_count: number;
  created_count: number;
  scores: DailyScoreRead[];
}

export interface ValidateScoringRuleRequest {
  tracker_id?: string | null;
  tracking_mode?: TrackingMode;
  scoring_rule_type: ScoringRuleType;
  scoring_config_json: Record<string, unknown>;
  test_values?: Record<string, unknown> | null;
}

export interface ValidateScoringRuleResponse {
  valid: boolean;
  normalized_config: Record<string, unknown>;
  preview_score: string | null;
  preview_status: string | null;
  preview_explanation: string | null;
  overlap_warnings: string[];
}

// ---------- M4: Core Reflections ----------

export type ReflectionPeriodType = 'daily' | 'weekly' | 'monthly';

export interface MissedTargetItem {
  tracker_id?: string | null;
  tracker_label?: string | null;
  reason_code: string;
  note?: string | null;
}

export interface ReflectionRead {
  id: string;
  user_id: string;
  period_type: ReflectionPeriodType;
  period_key: string;
  mood_rating: number | null;
  energy_rating: number | null;
  wins_text: string | null;
  friction_text: string | null;
  next_focus_text: string | null;
  missed_targets_json: MissedTargetItem[] | null;
  freeform_markdown: string | null;
  honesty_check_completed: boolean;
  created_at_utc: string;
  updated_at_utc: string;
  version: number;
}

export interface ReflectionLookupRead {
  exists: boolean;
  period_type: ReflectionPeriodType;
  period_key: string;
  reflection: ReflectionRead | null;
}

export interface ReflectionUpsert {
  version?: number | null;
  mood_rating?: number | null;
  energy_rating?: number | null;
  wins_text?: string | null;
  friction_text?: string | null;
  next_focus_text?: string | null;
  missed_targets_json?: MissedTargetItem[] | null;
  freeform_markdown?: string | null;
  honesty_check_completed?: boolean;
}

export interface ReflectionSummaryRead {
  period_key: string;
  exists: boolean;
  mood_rating: number | null;
  energy_rating: number | null;
  honesty_check_completed: boolean;
  has_wins: boolean;
  has_friction: boolean;
  updated_at_utc: string | null;
}

// ---------- M5: Analytics, Trends, Correlations & Gamification ----------

export type AnalyticsGranularity = 'daily' | 'weekly' | 'monthly' | 'yearly';
export type CorrelationStatus = 'computed' | 'insufficient_data' | 'zero_variance';
export type CorrelationStrength =
  'strong' | 'moderate' | 'weak' | 'negligible' | 'none' | 'insufficient';
export type CorrelationDirection = 'positive' | 'negative' | 'none';
export type ComparisonDirection = 'up' | 'down' | 'flat' | 'unavailable';

export interface DashboardTrendPoint {
  record_date: string;
  total_score: string | null;
  coverage_pct: string | null;
  is_valid_day: boolean;
  logged_count: number;
  scheduled_count: number;
  is_exempt: boolean;
}

export interface DayStateDistribution {
  total_days: number;
  logged_days: number;
  complete_days: number;
  partial_days: number;
  missed_days: number;
  exempt_days: number;
  unlogged_days: number;
  not_scheduled_days: number;
  valid_score_days: number;
  insufficient_coverage_days: number;
}

export interface WeekdayConsistencyItem {
  weekday: number;
  label: string;
  scheduled_days: number;
  logged_days: number;
  complete_days: number;
  exempt_days: number;
  coverage_pct: string | null;
  completion_rate_pct: string | null;
  avg_score: string | null;
}

export interface AnalyticsScorePoint {
  record_date: string;
  total_score: string | null;
  coverage_pct: string | null;
  is_valid_day: boolean;
  is_exempt: boolean;
  logged_count: number;
  scheduled_count: number;
  formula_version: string | null;
}

export interface AnalyticsReflectionSummary {
  daily_count: number;
  weekly_count: number;
  monthly_count: number;
  honesty_checks_completed: number;
  avg_mood: string | null;
  avg_energy: string | null;
}

export interface AnalyticsOverviewRead {
  from_date: string;
  to_date: string;
  timezone: string;
  week_start_day: number;
  include_archived: boolean;
  standard_tracker_count: number;
  avg_score: string | null;
  score_stddev: string | null;
  best_score: string | null;
  best_score_date: string | null;
  coverage_pct: string | null;
  completion_rate_pct: string | null;
  consistency_index_14d: string | null;
  avg_output_quality_index: string | null;
  current_streak_days: number;
  longest_streak_days: number;
  total_entries: number;
  day_states: DayStateDistribution;
  weekday_consistency: WeekdayConsistencyItem[];
  reflections: AnalyticsReflectionSummary;
  daily_scores: AnalyticsScorePoint[];
}

export interface TrendBucketPoint {
  bucket_key: string;
  start_date: string;
  end_date: string;
  total_days: number;
  scheduled_days: number;
  logged_days: number;
  complete_days: number;
  partial_days: number;
  missed_days: number;
  exempt_days: number;
  unlogged_days: number;
  not_scheduled_days: number;
  valid_score_days: number;
  insufficient_coverage_days: number;
  entry_count: number;
  avg_score: string | null;
  coverage_pct: string | null;
  completion_rate_pct: string | null;
  metric_value: string | null;
  metric_unit: string | null;
  metric_aggregation_mode: string | null;
  has_data: boolean;
  is_explicit_zero: boolean;
  avg_rating: string | null;
  formula_version: string | null;
}

export interface AnalyticsTrendsRead {
  from_date: string;
  to_date: string;
  granularity: AnalyticsGranularity;
  week_start_day: number;
  timezone: string;
  scope: 'overall' | 'tracker' | 'workspace' | 'category';
  scope_id: string | null;
  scope_name: string | null;
  metric_unit: string | null;
  metric_aggregation_mode: string | null;
  include_archived: boolean;
  buckets: TrendBucketPoint[];
}

export interface TrackerPerformanceItem {
  tracker_id: string;
  name: string;
  icon: string;
  color_token: string;
  workspace_id: string | null;
  workspace_name: string | null;
  category_id: string | null;
  category_name: string | null;
  tracking_mode: string;
  entry_mode: string;
  is_archived: boolean;
  scoring_enabled: boolean;
  primary_field_key: string | null;
  primary_field_type: string | null;
  primary_unit: string | null;
  aggregation_mode: string | null;
  scheduled_days: number;
  logged_days: number;
  complete_days: number;
  partial_days: number;
  missed_days: number;
  exempt_days: number;
  unlogged_days: number;
  not_scheduled_days: number;
  total_entries: number;
  coverage_pct: string | null;
  completion_rate_pct: string | null;
  metric_value: string | null;
  is_explicit_zero: boolean;
  avg_rating: string | null;
  avg_score: string | null;
  current_streak_days: number;
  longest_streak_days: number;
}

export interface GroupBreakdownItem {
  group_id: string | null;
  name: string;
  color_token: string;
  tracker_count: number;
  scheduled_tracker_days: number;
  logged_tracker_days: number;
  complete_tracker_days: number;
  partial_tracker_days: number;
  missed_tracker_days: number;
  exempt_tracker_days: number;
  total_entries: number;
  coverage_pct: string | null;
  completion_rate_pct: string | null;
  avg_score: string | null;
}

export interface AnalyticsBreakdownRead {
  from_date: string;
  to_date: string;
  timezone: string;
  include_archived: boolean;
  workspaces: GroupBreakdownItem[];
  categories: GroupBreakdownItem[];
  trackers: TrackerPerformanceItem[];
}

export interface PeriodWindowSummary {
  from_date: string;
  to_date: string;
  total_days: number;
  logged_days: number;
  complete_days: number;
  exempt_days: number;
  valid_score_days: number;
  total_entries: number;
  avg_score: string | null;
  coverage_pct: string | null;
  completion_rate_pct: string | null;
  metric_value: string | null;
  metric_unit: string | null;
  avg_rating: string | null;
  avg_mood: string | null;
  avg_energy: string | null;
}

export interface ComparisonDeltaItem {
  metric_key: string;
  label: string;
  unit: string | null;
  period_a: string | null;
  period_b: string | null;
  delta: string | null;
  pct_change: string | null;
  direction: ComparisonDirection;
}

export interface TrackerDeltaItem {
  tracker_id: string;
  name: string;
  color_token: string;
  primary_unit: string | null;
  period_a_coverage_pct: string | null;
  period_b_coverage_pct: string | null;
  coverage_delta: string | null;
  period_a_completion_pct: string | null;
  period_b_completion_pct: string | null;
  completion_delta: string | null;
  period_a_metric: string | null;
  period_b_metric: string | null;
  metric_delta: string | null;
}

export interface AnalyticsCompareRead {
  scope: 'overall' | 'tracker' | 'workspace' | 'category';
  scope_id: string | null;
  scope_name: string | null;
  timezone: string;
  period_a: PeriodWindowSummary;
  period_b: PeriodWindowSummary;
  deltas: ComparisonDeltaItem[];
  tracker_deltas: TrackerDeltaItem[];
}

export interface CorrelationSeriesOption {
  key: string;
  label: string;
  kind: 'overall' | 'reflection' | 'tracker_metric' | 'tracker_rating';
  unit: string | null;
  tracker_id: string | null;
}

export interface CorrelationPoint {
  record_date: string;
  x: string;
  y: string;
}

export interface CorrelationEvaluationRead {
  series_x_key: string;
  series_x_label: string;
  series_x_unit: string | null;
  series_y_key: string;
  series_y_label: string;
  series_y_unit: string | null;
  status: CorrelationStatus;
  sample_size: number;
  min_required: number;
  date_from: string | null;
  date_to: string | null;
  pearson_r: string | null;
  strength: CorrelationStrength;
  direction: CorrelationDirection;
  message: string;
  causation_disclaimer: string;
  points: CorrelationPoint[];
}

export interface AnalyticsCorrelationsRead {
  from_date: string;
  to_date: string;
  timezone: string;
  min_required_samples: number;
  causation_disclaimer: string;
  available_series: CorrelationSeriesOption[];
  selected: CorrelationEvaluationRead | null;
  discovered: CorrelationEvaluationRead[];
}

export type GamificationEventType =
  'daily_xp' | 'streak_bonus' | 'milestone_bonus' | 'achievement' | 'manual_adjust';

export type AchievementCategory = 'streak_bonus' | 'milestone_bonus' | 'achievement';

export interface GamificationEventRead {
  id: string;
  record_date: string;
  event_type: GamificationEventType;
  code: string;
  title: string | null;
  xp_delta: number;
  metadata_json: Record<string, unknown> | null;
  created_at_utc: string;
}

export interface GamificationHistoryRead {
  total_count: number;
  limit: number;
  offset: number;
  items: GamificationEventRead[];
}

export interface AchievementItemRead {
  code: string;
  category: AchievementCategory;
  title: string;
  description: string;
  xp_reward: number;
  unlocked: boolean;
  unlocked_at_date: string | null;
  unlocked_at_utc: string | null;
  progress_current: number;
  progress_target: number;
  progress_pct: string;
}

export interface AchievementsCatalogRead {
  unlocked_count: number;
  total_count: number;
  items: AchievementItemRead[];
}

export interface DailyXpPoint {
  record_date: string;
  xp: number;
}

export interface GamificationProfileRead {
  gamification_enabled: boolean;
  total_xp: number;
  level: number;
  current_level_xp: number;
  xp_for_next_level: number;
  progress_pct: string;
  current_streak_days: number;
  longest_streak_days: number;
  grace_tokens_available: number;
  grace_days_used_last_7d: number;
  active_days_total: number;
  valid_score_days_total: number;
  reflections_total: number;
  unlocked_achievements: number;
  total_achievements: number;
  daily_xp_30d: DailyXpPoint[];
  recent_events: GamificationEventRead[];
}

export interface GamificationSyncResponse {
  gamification_enabled: boolean;
  newly_granted_count: number;
  newly_granted_xp: number;
  newly_granted_codes: string[];
  profile: GamificationProfileRead;
}

export interface GamificationDashboardSummary {
  gamification_enabled: boolean;
  level: number;
  total_xp: number;
  current_level_xp: number;
  xp_for_next_level: number;
  progress_pct: string;
  unlocked_achievements: number;
  total_achievements: number;
  grace_tokens_available: number;
  longest_streak_days: number;
}
