import { ApiError } from './errors';
import type {
  AchievementsCatalogRead,
  AggregationPeriod,
  AnalyticsBreakdownRead,
  AnalyticsCompareRead,
  AnalyticsCorrelationsRead,
  AnalyticsGranularity,
  AnalyticsOverviewRead,
  AnalyticsTrendsRead,
  CalendarHeatmapRead,
  CalendarMonthRead,
  CalendarWeekRead,
  CategoryCreate,
  CategoryRead,
  CategoryUpdate,
  DailyScoreRead,
  DashboardTodayRead,
  DashboardWidgetRead,
  DayFlagsRead,
  DayInspectorSummariesRead,
  DayMarkRead,
  DayMarkUpsert,
  ForgotPasswordResponse,
  FormulaVersionCreate,
  FormulaVersionRead,
  GamificationEventType,
  GamificationHistoryRead,
  GamificationProfileRead,
  GamificationSyncResponse,
  PaginatedEntriesRead,
  PresetStatusKind,
  RatingPreviewRequest,
  RatingPreviewResponse,
  RecalculateRequest,
  RecalculateResponse,
  RecoveryStatusResponse,
  ReflectionLookupRead,
  ReflectionPeriodType,
  ReflectionRead,
  ReflectionUpsert,
  ResetPasswordResponse,
  StatusPresetRead,
  TemplateRead,
  TrackerAggregationsResponse,
  TrackerCreate,
  TrackerEntryCreate,
  TrackerEntryRead,
  TrackerEntryUpdate,
  TrackerFieldCreate,
  TrackerFieldRead,
  TrackerFieldUpdate,
  TrackerRead,
  TrackerUpdate,
  ValidateScoringRuleRequest,
  ValidateScoringRuleResponse,
  Visibility,
  WidgetCreate,
  WidgetUpdate,
  WorkspaceCreate,
  WorkspaceRead,
  WorkspaceUpdate,
} from './platformTypes';

export const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? '/api/v1';
const CSRF_HEADER_VALUE = 'sankalpa-web';
const REFRESH_LOCK_NAME = 'sankalpa_auth_refresh';

export interface HealthResponse {
  status: string;
  db: string;
  sqlite_journal_mode: string | null;
  sqlite_foreign_keys: boolean | null;
  schema_revision: string | null;
  app_version: string;
}

export interface UserPublic {
  id: string;
  email: string;
  display_name: string;
  role: string;
  is_active: boolean;
  last_login_at_utc: string | null;
  created_at_utc: string;
}

export interface AuthTokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: UserPublic;
}

export interface SetupStatusResponse {
  initialized: boolean;
}

export type MissingPolicy = 'normalize_active' | 'neutral_baseline' | 'zero_unlogged';

export interface ScoringTargets {
  study_productivity: {
    study_target_minutes: number;
    deep_work_ratio_target: number;
  };
  digital_discipline: {
    distracting_daily_limit_min: number;
    distracting_hard_cap_min: number;
    late_night_limit_min: number;
  };
  nutrition: {
    calories_target: number;
    calories_tolerance_pct: number;
    protein_target_g: number;
    water_target_ml: number;
    junk_meals_max: number;
  };
  fitness_activity: {
    workout_target_minutes: number;
    steps_target: number;
  };
  sleep_recovery: {
    sleep_target_minutes: number;
    sleep_min_full_minutes: number;
    sleep_max_full_minutes: number;
    target_bedtime_local: string;
    bedtime_tolerance_min: number;
  };
  personal_habits: {
    core_habit_weight: number;
  };
  financial_discipline: {
    daily_spend_target: string;
  };
  goal_completion: {
    max_pinned_daily_goals: number;
  };
  time_management: {
    morning_plan_cutoff_local: string;
    max_distractions_per_hour: number;
  };
  self_discipline_consistency: {
    min_valid_categories: number;
  };
}

export interface SettingsRead {
  user_id: string;
  display_name: string;
  email: string;
  timezone: string;
  currency: string;
  week_start_day: number;
  targets_json: ScoringTargets;
  active_formula_version: string;
  scoring_missing_policy: MissingPolicy;
  scoring_min_coverage_pct?: string;
  gamification_enabled?: boolean;
  hide_private_mode: boolean;
  vault_enabled: boolean;
  vault_autolock_seconds: number;
  vault_include_restraint_signal: boolean;
  updated_at_utc: string;
  version: number;
}

export interface SettingsUpdate {
  version: number;
  display_name?: string;
  timezone?: string;
  currency?: string;
  week_start_day?: number;
  targets_json?: ScoringTargets;
  active_formula_version?: string;
  scoring_missing_policy?: MissingPolicy;
  scoring_min_coverage_pct?: string;
  gamification_enabled?: boolean;
  hide_private_mode?: boolean;
  vault_autolock_seconds?: number;
  vault_include_restraint_signal?: boolean;
}

export interface SetupRequest {
  email: string;
  display_name: string;
  password: string;
  timezone: string;
  currency: string;
  week_start_day: number;
  targets_json?: ScoringTargets;
}

export interface LoginRequest {
  email: string;
  password: string;
}

// M6: Online SQLite Backups & Account Self-Service types
export type BackupTrigger = 'manual' | 'scheduled' | 'pre_restore';

export interface BackupRetentionPolicy {
  daily: number;
  monthly: number;
}

export interface BackupRecord {
  filename: string;
  created_at_utc: string;
  size_bytes: number;
  sha256: string;
  schema_revision: string | null;
  sha256_ok: boolean;
  quick_check_ok: boolean;
  foreign_key_check_ok: boolean;
  file_exists?: boolean;
  trigger: BackupTrigger;
  last_verified_at_utc: string | null;
}

export interface BackupListResponse {
  backup_dir_label: string;
  retention: BackupRetentionPolicy;
  latest_healthy_at_utc: string | null;
  total_size_bytes: number;
  backups: BackupRecord[];
  warning: string | null;
}

export interface BackupCreateResponse {
  backup: BackupRecord;
  pruned_count: number;
}

export interface BackupVerifyResponse {
  filename: string;
  exists: boolean;
  sha256_match: boolean;
  quick_check_ok: boolean;
  foreign_key_check_ok: boolean;
  verified_at_utc: string;
  error: string | null;
}

export interface ChangePasswordRequest {
  current_password: string;
  new_password: string;
}

export interface ChangePasswordResponse extends AuthTokenResponse {
  revoked_other_sessions: number;
}

export interface SessionPublic {
  id: string;
  is_current: boolean;
  user_agent: string | null;
  ip_address: string | null;
  created_at_utc: string;
  last_used_at_utc: string;
  expires_at_utc: string;
}

export interface RevokeOtherSessionsResponse {
  revoked_count: number;
}

export interface DeleteAccountRequest {
  current_password: string;
  confirm_email: string;
  confirm_phrase: string;
}

export type ExportFormat = 'json' | 'csv';

// Access token lives strictly in JS memory — never localStorage or sessionStorage.
let inMemoryAccessToken: string | null = null;
let refreshInFlight: Promise<AuthTokenResponse | null> | null = null;
let onSessionExpiredCallback: (() => void) | null = null;
let apiOfflineMode = false;

export function setApiOfflineMode(offline: boolean): void {
  apiOfflineMode = offline;
}

export function isApiOfflineMode(): boolean {
  return apiOfflineMode;
}

export function setAccessToken(token: string | null): void {
  inMemoryAccessToken = token;
}

export function getAccessToken(): string | null {
  return inMemoryAccessToken;
}

export function registerSessionExpiredHandler(handler: (() => void) | null): void {
  onSessionExpiredCallback = handler;
}

interface RequestOptions extends Omit<RequestInit, 'body'> {
  body?: unknown;
  skipAuth?: boolean;
  skipRefresh?: boolean;
}

async function parseErrorResponse(response: Response): Promise<ApiError> {
  const headerReqId = response.headers.get('X-Request-ID');
  try {
    const data = (await response.json()) as {
      error?: {
        code?: string;
        message?: string;
        details?: Record<string, unknown>;
        request_id?: string;
      };
    };
    if (data.error) {
      return new ApiError({
        status: response.status,
        code: data.error.code ?? `HTTP_${response.status}`,
        message: data.error.message ?? 'Request failed.',
        details: data.error.details ?? {},
        requestId: data.error.request_id ?? headerReqId,
      });
    }
  } catch {
    // Non-JSON error body
  }
  return new ApiError({
    status: response.status,
    code: `HTTP_${response.status}`,
    message: `Request failed with status ${response.status}.`,
    requestId: headerReqId,
  });
}

async function executeRefreshFetch(): Promise<AuthTokenResponse | null> {
  try {
    const response = await fetch(`${API_BASE_URL}/auth/refresh`, {
      method: 'POST',
      credentials: 'include',
      headers: {
        'X-Requested-With': CSRF_HEADER_VALUE,
      },
    });
    if (!response.ok) {
      setAccessToken(null);
      return null;
    }
    const data = (await response.json()) as AuthTokenResponse;
    setAccessToken(data.access_token);
    return data;
  } catch {
    setAccessToken(null);
    return null;
  }
}

async function withRefreshLock<T>(task: () => Promise<T>): Promise<T> {
  if (typeof navigator !== 'undefined' && typeof navigator.locks?.request === 'function') {
    let result!: T;
    try {
      await navigator.locks.request(REFRESH_LOCK_NAME, async () => {
        result = await task();
      });
      return result;
    } catch (err) {
      if (err instanceof DOMException && err.name === 'SecurityError') {
        return task();
      }
      throw err;
    }
  }
  return task();
}

async function performSilentRefresh(): Promise<AuthTokenResponse | null> {
  if (refreshInFlight) return refreshInFlight;

  refreshInFlight = (async () => {
    try {
      return await withRefreshLock(executeRefreshFetch);
    } catch {
      setAccessToken(null);
      return null;
    } finally {
      refreshInFlight = null;
    }
  })();

  return refreshInFlight;
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { body, skipAuth = false, skipRefresh = false, headers: customHeaders, ...rest } = options;
  const method = (rest.method ?? 'GET').toUpperCase();
  const isMutation = method !== 'GET' && method !== 'HEAD' && method !== 'OPTIONS';
  const browserOffline = typeof navigator !== 'undefined' && navigator.onLine === false;

  if (
    isMutation &&
    path !== '/health' &&
    path !== '/auth/logout' &&
    (apiOfflineMode || browserOffline)
  ) {
    throw new ApiError({
      status: 0,
      code: 'OFFLINE_READ_ONLY',
      message: 'You are offline. Reconnect to the local SANKALPA server to save changes.',
    });
  }

  const headers = new Headers(customHeaders);
  headers.set('X-Requested-With', CSRF_HEADER_VALUE);
  if (body !== undefined) {
    headers.set('Content-Type', 'application/json');
  }
  const tokenUsed = !skipAuth ? inMemoryAccessToken : null;
  if (tokenUsed) {
    headers.set('Authorization', `Bearer ${tokenUsed}`);
  }

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...rest,
      credentials: 'include',
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new ApiError({
      status: 0,
      code: 'NETWORK_ERROR',
      message: 'Unable to reach the local SANKALPA API. Ensure the backend server is running.',
    });
  }

  if (response.status === 401 && !skipAuth && !skipRefresh) {
    if (inMemoryAccessToken && inMemoryAccessToken !== tokenUsed) {
      return request<T>(path, { ...options, skipRefresh: true });
    }
    const refreshed = await performSilentRefresh();
    if (refreshed) {
      return request<T>(path, { ...options, skipRefresh: true });
    }
    onSessionExpiredCallback?.();
  }

  if (!response.ok) {
    throw await parseErrorResponse(response);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}

export const apiClient = {
  getHealth: () => request<HealthResponse>('/health', { skipAuth: true, skipRefresh: true }),
  getSetupStatus: () =>
    request<SetupStatusResponse>('/setup/status', { skipAuth: true, skipRefresh: true }),
  runSetup: (payload: SetupRequest) =>
    request<AuthTokenResponse>('/setup', {
      method: 'POST',
      body: payload,
      skipAuth: true,
      skipRefresh: true,
    }),
  login: (payload: LoginRequest) =>
    request<AuthTokenResponse>('/auth/login', {
      method: 'POST',
      body: payload,
      skipAuth: true,
      skipRefresh: true,
    }),
  refresh: () => performSilentRefresh(),
  logout: () =>
    request<void>('/auth/logout', {
      method: 'POST',
      skipAuth: true,
      skipRefresh: true,
    }),
  getMe: () => request<UserPublic>('/auth/me'),
  getSettings: () => request<SettingsRead>('/settings'),
  updateSettings: (payload: SettingsUpdate) =>
    request<SettingsRead>('/settings', { method: 'PATCH', body: payload }),

  // Optional Email Password Recovery (ARD-13)
  getRecoveryStatus: () =>
    request<RecoveryStatusResponse>('/auth/recovery-status', {
      skipAuth: true,
      skipRefresh: true,
    }),
  requestPasswordReset: (email: string) =>
    request<ForgotPasswordResponse>('/auth/forgot-password', {
      method: 'POST',
      body: { email },
      skipAuth: true,
      skipRefresh: true,
    }),
  confirmPasswordReset: (token: string, new_password: string) =>
    request<ResetPasswordResponse>('/auth/reset-password', {
      method: 'POST',
      body: { token, new_password },
      skipAuth: true,
      skipRefresh: true,
    }),

  // Workspaces & Categories (ARD-03, ARD-14)
  listWorkspaces: (includeArchived = false) =>
    request<WorkspaceRead[]>(`/workspaces?include_archived=${includeArchived}`),
  getWorkspace: (id: string) => request<WorkspaceRead>(`/workspaces/${id}`),
  createWorkspace: (payload: WorkspaceCreate) =>
    request<WorkspaceRead>('/workspaces', { method: 'POST', body: payload }),
  updateWorkspace: (id: string, payload: WorkspaceUpdate) =>
    request<WorkspaceRead>(`/workspaces/${id}`, { method: 'PATCH', body: payload }),
  archiveWorkspace: (id: string) =>
    request<WorkspaceRead>(`/workspaces/${id}/archive`, { method: 'POST' }),
  restoreWorkspace: (id: string) =>
    request<WorkspaceRead>(`/workspaces/${id}/restore`, { method: 'POST' }),
  deleteWorkspace: (id: string) => request<void>(`/workspaces/${id}`, { method: 'DELETE' }),
  listCategories: (workspaceId: string, includeArchived = false) =>
    request<CategoryRead[]>(
      `/workspaces/${workspaceId}/categories?include_archived=${includeArchived}`,
    ),
  createCategory: (workspaceId: string, payload: CategoryCreate) =>
    request<CategoryRead>(`/workspaces/${workspaceId}/categories`, {
      method: 'POST',
      body: payload,
    }),
  updateCategory: (id: string, payload: CategoryUpdate) =>
    request<CategoryRead>(`/categories/${id}`, { method: 'PATCH', body: payload }),
  archiveCategory: (id: string) =>
    request<CategoryRead>(`/categories/${id}/archive`, { method: 'POST' }),
  restoreCategory: (id: string) =>
    request<CategoryRead>(`/categories/${id}/restore`, { method: 'POST' }),
  deleteCategory: (id: string) => request<void>(`/categories/${id}`, { method: 'DELETE' }),

  // Trackers, Fields, Entries, Ratings & Aggregations (ARD-02, 09, 11, 14, 15)
  listTrackers: (params?: {
    workspaceId?: string;
    includeArchived?: boolean;
    includePrivate?: boolean;
    visibility?: Visibility;
  }) => {
    const qs = new URLSearchParams();
    if (params?.workspaceId) qs.set('workspace_id', params.workspaceId);
    if (params?.includeArchived) qs.set('include_archived', 'true');
    if (params?.includePrivate) qs.set('include_private', 'true');
    if (params?.visibility) qs.set('visibility', params.visibility);
    const suffix = qs.toString() ? `?${qs.toString()}` : '';
    return request<TrackerRead[]>(`/trackers${suffix}`);
  },
  getTracker: (id: string) => request<TrackerRead>(`/trackers/${id}`),
  createTracker: (payload: TrackerCreate) =>
    request<TrackerRead>('/trackers', { method: 'POST', body: payload }),
  updateTracker: (id: string, payload: TrackerUpdate) =>
    request<TrackerRead>(`/trackers/${id}`, { method: 'PATCH', body: payload }),
  archiveTracker: (id: string) =>
    request<TrackerRead>(`/trackers/${id}/archive`, { method: 'POST' }),
  restoreTracker: (id: string) =>
    request<TrackerRead>(`/trackers/${id}/restore`, { method: 'POST' }),
  deleteTracker: (id: string) => request<void>(`/trackers/${id}`, { method: 'DELETE' }),
  previewRating: (payload: RatingPreviewRequest) =>
    request<RatingPreviewResponse>('/trackers/rating-preview', { method: 'POST', body: payload }),
  addTrackerField: (trackerId: string, payload: TrackerFieldCreate) =>
    request<TrackerFieldRead>(`/trackers/${trackerId}/fields`, { method: 'POST', body: payload }),
  updateTrackerField: (trackerId: string, fieldId: string, payload: TrackerFieldUpdate) =>
    request<TrackerFieldRead>(`/trackers/${trackerId}/fields/${fieldId}`, {
      method: 'PATCH',
      body: payload,
    }),
  archiveTrackerField: (trackerId: string, fieldId: string) =>
    request<TrackerFieldRead>(`/trackers/${trackerId}/fields/${fieldId}/archive`, {
      method: 'POST',
    }),
  listEntries: (
    trackerId: string,
    params?: { from?: string; to?: string; limit?: number; cursor?: string },
  ) => {
    const qs = new URLSearchParams();
    if (params?.from) qs.set('from', params.from);
    if (params?.to) qs.set('to', params.to);
    if (params?.limit) qs.set('limit', String(params.limit));
    if (params?.cursor) qs.set('cursor', params.cursor);
    const suffix = qs.toString() ? `?${qs.toString()}` : '';
    return request<PaginatedEntriesRead>(`/trackers/${trackerId}/entries${suffix}`);
  },
  createEntry: (trackerId: string, payload: TrackerEntryCreate) =>
    request<TrackerEntryRead>(`/trackers/${trackerId}/entries`, { method: 'POST', body: payload }),
  updateEntry: (entryId: string, payload: TrackerEntryUpdate) =>
    request<TrackerEntryRead>(`/entries/${entryId}`, { method: 'PATCH', body: payload }),
  deleteEntry: (entryId: string) => request<void>(`/entries/${entryId}`, { method: 'DELETE' }),
  getTrackerAggregations: (
    trackerId: string,
    params: {
      period: AggregationPeriod;
      from: string;
      to: string;
      fields?: string;
      aggregation?: string;
      groupByFieldKey?: string;
    },
  ) => {
    const qs = new URLSearchParams({
      period: params.period,
      from: params.from,
      to: params.to,
    });
    if (params.fields) qs.set('fields', params.fields);
    if (params.aggregation) qs.set('aggregation', params.aggregation);
    if (params.groupByFieldKey) qs.set('group_by_field_key', params.groupByFieldKey);
    return request<TrackerAggregationsResponse>(`/trackers/${trackerId}/aggregations?${qs}`);
  },

  // Templates
  listTemplates: (scope?: 'system_starter' | 'user_custom') =>
    request<TemplateRead[]>(scope ? `/templates?scope=${scope}` : '/templates'),
  saveAsTemplate: (payload: {
    tracker_id: string;
    name: string;
    description?: string | null;
    icon?: string;
    suggested_workspace_name?: string | null;
  }) => request<TemplateRead>('/templates', { method: 'POST', body: payload }),
  instantiateTemplate: (
    templateId: string,
    payload: {
      workspace_id?: string | null;
      create_suggested_workspace?: boolean;
      category_id?: string | null;
      name_override?: string | null;
      visibility?: Visibility;
    },
  ) =>
    request<TrackerRead>(`/templates/${templateId}/instantiate`, {
      method: 'POST',
      body: payload,
    }),
  archiveTemplate: (templateId: string) =>
    request<TemplateRead>(`/templates/${templateId}/archive`, { method: 'POST' }),

  // Calendar Presets, Marks, Month/Day & Rebuild (ARD-10)
  listStatusPresets: (includeArchived = false) =>
    request<StatusPresetRead[]>(`/calendar/status-presets?include_archived=${includeArchived}`),
  createStatusPreset: (payload: {
    status_key: string;
    label: string;
    status_kind: PresetStatusKind;
    color_token: string;
    sort_order?: number;
  }) => request<StatusPresetRead>('/calendar/status-presets', { method: 'POST', body: payload }),
  updateStatusPreset: (
    id: string,
    payload: {
      version: number;
      label?: string;
      status_kind?: PresetStatusKind;
      color_token?: string;
      sort_order?: number;
    },
  ) =>
    request<StatusPresetRead>(`/calendar/status-presets/${id}`, {
      method: 'PATCH',
      body: payload,
    }),
  archiveStatusPreset: (id: string) =>
    request<StatusPresetRead>(`/calendar/status-presets/${id}/archive`, { method: 'POST' }),
  upsertOverallMark: (dateStr: string, payload: DayMarkUpsert) =>
    request<DayMarkRead>(`/calendar/marks/${dateStr}`, { method: 'PUT', body: payload }),
  deleteOverallMark: (dateStr: string) =>
    request<void>(`/calendar/marks/${dateStr}`, { method: 'DELETE' }),
  upsertTrackerMark: (trackerId: string, dateStr: string, payload: DayMarkUpsert) =>
    request<DayMarkRead>(`/trackers/${trackerId}/calendar/marks/${dateStr}`, {
      method: 'PUT',
      body: payload,
    }),
  deleteTrackerMark: (trackerId: string, dateStr: string) =>
    request<void>(`/trackers/${trackerId}/calendar/marks/${dateStr}`, { method: 'DELETE' }),
  getOverallMonth: (year: number, month: number) =>
    request<CalendarMonthRead>(`/calendar/month?year=${year}&month=${month}`),
  getTrackerMonth: (trackerId: string, year: number, month: number) =>
    request<CalendarMonthRead>(`/trackers/${trackerId}/calendar/month?year=${year}&month=${month}`),
  getOverallHeatmap: (year?: number, trackerId?: string) => {
    const qs = new URLSearchParams();
    if (year !== undefined) qs.set('year', String(year));
    if (trackerId) qs.set('tracker_id', trackerId);
    const suffix = qs.toString() ? `?${qs.toString()}` : '';
    return request<CalendarHeatmapRead>(`/calendar/heatmap${suffix}`);
  },
  getTrackerHeatmap: (trackerId: string, year?: number) => {
    const suffix = year !== undefined ? `?year=${year}` : '';
    return request<CalendarHeatmapRead>(`/trackers/${trackerId}/calendar/heatmap${suffix}`);
  },
  getWeekMatrix: (dateStr?: string, includeArchived = false) => {
    const qs = new URLSearchParams();
    if (dateStr) qs.set('date', dateStr);
    if (includeArchived) qs.set('include_archived', 'true');
    const suffix = qs.toString() ? `?${qs.toString()}` : '';
    return request<CalendarWeekRead>(`/calendar/week${suffix}`);
  },
  getDaySummaries: (dateStr: string, includeEntries = false) =>
    request<DayInspectorSummariesRead>(
      `/calendar/day/${dateStr}/summaries${includeEntries ? '?include_entries=true' : ''}`,
    ),
  updateDayFlags: (
    dateStr: string,
    payload: {
      is_rest_day: boolean;
      is_sick_or_travel_day: boolean;
      zero_spend_confirmed: boolean;
    },
  ) => request<DayFlagsRead>(`/calendar/day/${dateStr}/flags`, { method: 'PUT', body: payload }),
  rebuildSummaries: (payload: { from_date: string; to_date: string; tracker_id?: string | null }) =>
    request<{ from_date: string; to_date: string; tracker_count: number; rebuilt_rows: number }>(
      '/calendar/rebuild',
      { method: 'POST', body: payload },
    ),

  // Dashboard Widgets & Batched Today Read (ARD-06, ARD-11)
  getDashboardToday: () => request<DashboardTodayRead>('/dashboard/today'),
  listDashboardWidgets: () => request<DashboardWidgetRead[]>('/dashboard/widgets'),
  createDashboardWidget: (payload: WidgetCreate) =>
    request<DashboardWidgetRead>('/dashboard/widgets', { method: 'POST', body: payload }),
  updateDashboardWidget: (widgetId: string, payload: WidgetUpdate) =>
    request<DashboardWidgetRead>(`/dashboard/widgets/${widgetId}`, {
      method: 'PATCH',
      body: payload,
    }),
  deleteDashboardWidget: (widgetId: string) =>
    request<void>(`/dashboard/widgets/${widgetId}`, { method: 'DELETE' }),
  reorderDashboardWidgets: (orderedIds: string[]) =>
    request<DashboardWidgetRead[]>('/dashboard/widgets/reorder', {
      method: 'PUT',
      body: { ordered_ids: orderedIds },
    }),
  resetDashboardWidgets: () =>
    request<DashboardWidgetRead[]>('/dashboard/widgets/reset', { method: 'POST' }),

  // M4: Configurable Scoring Engine v2.0.0 & Formula Versioning
  listFormulaVersions: () => request<FormulaVersionRead[]>('/scoring/formulas'),
  createFormulaVersion: (payload: FormulaVersionCreate) =>
    request<FormulaVersionRead>('/scoring/formulas', { method: 'POST', body: payload }),
  activateFormulaVersion: (version: string) =>
    request<FormulaVersionRead>(`/scoring/formulas/${encodeURIComponent(version)}/activate`, {
      method: 'POST',
    }),
  getDailyScore: (dateStr: string) => request<DailyScoreRead>(`/scoring/daily/${dateStr}`),
  getDailyScoreHistory: (dateStr: string) =>
    request<DailyScoreRead[]>(`/scoring/daily/${dateStr}/history`),
  getScoresInRange: (fromDate: string, toDate: string) =>
    request<DailyScoreRead[]>(
      `/scoring/range?from=${encodeURIComponent(fromDate)}&to=${encodeURIComponent(toDate)}`,
    ),
  recalculateScores: (payload: RecalculateRequest) =>
    request<RecalculateResponse>('/scoring/recalculate', { method: 'POST', body: payload }),
  validateScoringRule: (payload: ValidateScoringRuleRequest) =>
    request<ValidateScoringRuleResponse>('/scoring/validate-rule', {
      method: 'POST',
      body: payload,
    }),

  // M4: Core System Reflections
  listReflections: (params?: {
    periodType?: ReflectionPeriodType;
    fromKey?: string;
    toKey?: string;
    limit?: number;
    offset?: number;
  }) => {
    const qs = new URLSearchParams();
    if (params?.periodType) qs.set('period_type', params.periodType);
    if (params?.fromKey) qs.set('from_key', params.fromKey);
    if (params?.toKey) qs.set('to_key', params.toKey);
    if (params?.limit !== undefined) qs.set('limit', String(params.limit));
    if (params?.offset !== undefined) qs.set('offset', String(params.offset));
    const suffix = qs.toString() ? `?${qs.toString()}` : '';
    return request<ReflectionRead[]>(`/reflections${suffix}`);
  },
  searchReflections: (q: string, periodType?: ReflectionPeriodType, limit = 30) => {
    const qs = new URLSearchParams({ q, limit: String(limit) });
    if (periodType) qs.set('period_type', periodType);
    return request<ReflectionRead[]>(`/reflections/search?${qs.toString()}`);
  },
  getReflection: (periodType: ReflectionPeriodType, periodKey: string) =>
    request<ReflectionLookupRead>(`/reflections/${periodType}/${encodeURIComponent(periodKey)}`),
  upsertReflection: (
    periodType: ReflectionPeriodType,
    periodKey: string,
    payload: ReflectionUpsert,
  ) =>
    request<ReflectionRead>(`/reflections/${periodType}/${encodeURIComponent(periodKey)}`, {
      method: 'PUT',
      body: payload,
    }),
  deleteReflection: (periodType: ReflectionPeriodType, periodKey: string) =>
    request<void>(`/reflections/${periodType}/${encodeURIComponent(periodKey)}`, {
      method: 'DELETE',
    }),

  // M5: Analytics, Trends, Correlations & Gamification
  getAnalyticsOverview: (params?: {
    fromDate?: string;
    toDate?: string;
    preset?: string;
    includeArchived?: boolean;
  }) => {
    const qs = new URLSearchParams();
    if (params?.fromDate) qs.set('from_date', params.fromDate);
    if (params?.toDate) qs.set('to_date', params.toDate);
    if (params?.preset) qs.set('preset', params.preset);
    if (params?.includeArchived) qs.set('include_archived', 'true');
    const suffix = qs.toString() ? `?${qs.toString()}` : '';
    return request<AnalyticsOverviewRead>(`/analytics/overview${suffix}`);
  },
  getAnalyticsTrends: (params?: {
    fromDate?: string;
    toDate?: string;
    granularity?: AnalyticsGranularity;
    trackerId?: string;
    workspaceId?: string;
    categoryId?: string;
    includeArchived?: boolean;
  }) => {
    const qs = new URLSearchParams();
    if (params?.fromDate) qs.set('from_date', params.fromDate);
    if (params?.toDate) qs.set('to_date', params.toDate);
    if (params?.granularity) qs.set('granularity', params.granularity);
    if (params?.trackerId) qs.set('tracker_id', params.trackerId);
    if (params?.workspaceId) qs.set('workspace_id', params.workspaceId);
    if (params?.categoryId) qs.set('category_id', params.categoryId);
    if (params?.includeArchived) qs.set('include_archived', 'true');
    const suffix = qs.toString() ? `?${qs.toString()}` : '';
    return request<AnalyticsTrendsRead>(`/analytics/trends${suffix}`);
  },
  getAnalyticsBreakdown: (params?: {
    fromDate?: string;
    toDate?: string;
    includeArchived?: boolean;
  }) => {
    const qs = new URLSearchParams();
    if (params?.fromDate) qs.set('from_date', params.fromDate);
    if (params?.toDate) qs.set('to_date', params.toDate);
    if (params?.includeArchived) qs.set('include_archived', 'true');
    const suffix = qs.toString() ? `?${qs.toString()}` : '';
    return request<AnalyticsBreakdownRead>(`/analytics/breakdown${suffix}`);
  },
  getAnalyticsCompare: (params?: {
    preset?: string;
    periodAFrom?: string;
    periodATo?: string;
    periodBFrom?: string;
    periodBTo?: string;
    trackerId?: string;
    workspaceId?: string;
    categoryId?: string;
    includeArchived?: boolean;
  }) => {
    const qs = new URLSearchParams();
    if (params?.preset) qs.set('preset', params.preset);
    if (params?.periodAFrom) qs.set('period_a_from', params.periodAFrom);
    if (params?.periodATo) qs.set('period_a_to', params.periodATo);
    if (params?.periodBFrom) qs.set('period_b_from', params.periodBFrom);
    if (params?.periodBTo) qs.set('period_b_to', params.periodBTo);
    if (params?.trackerId) qs.set('tracker_id', params.trackerId);
    if (params?.workspaceId) qs.set('workspace_id', params.workspaceId);
    if (params?.categoryId) qs.set('category_id', params.categoryId);
    if (params?.includeArchived) qs.set('include_archived', 'true');
    const suffix = qs.toString() ? `?${qs.toString()}` : '';
    return request<AnalyticsCompareRead>(`/analytics/compare${suffix}`);
  },
  getAnalyticsCorrelations: (params?: {
    fromDate?: string;
    toDate?: string;
    seriesX?: string;
    seriesY?: string;
    includeArchived?: boolean;
  }) => {
    const qs = new URLSearchParams();
    if (params?.fromDate) qs.set('from_date', params.fromDate);
    if (params?.toDate) qs.set('to_date', params.toDate);
    if (params?.seriesX) qs.set('series_x', params.seriesX);
    if (params?.seriesY) qs.set('series_y', params.seriesY);
    if (params?.includeArchived) qs.set('include_archived', 'true');
    const suffix = qs.toString() ? `?${qs.toString()}` : '';
    return request<AnalyticsCorrelationsRead>(`/analytics/correlations${suffix}`);
  },
  getGamificationProfile: () => request<GamificationProfileRead>('/gamification/profile'),
  getGamificationHistory: (params?: {
    eventType?: GamificationEventType;
    fromDate?: string;
    toDate?: string;
    limit?: number;
    offset?: number;
  }) => {
    const qs = new URLSearchParams();
    if (params?.eventType) qs.set('event_type', params.eventType);
    if (params?.fromDate) qs.set('from_date', params.fromDate);
    if (params?.toDate) qs.set('to_date', params.toDate);
    if (params?.limit !== undefined) qs.set('limit', String(params.limit));
    if (params?.offset !== undefined) qs.set('offset', String(params.offset));
    const suffix = qs.toString() ? `?${qs.toString()}` : '';
    return request<GamificationHistoryRead>(`/gamification/history${suffix}`);
  },
  getGamificationAchievements: () => request<AchievementsCatalogRead>('/gamification/achievements'),
  syncGamificationRewards: () =>
    request<GamificationSyncResponse>('/gamification/sync', { method: 'POST' }),

  // M6: Online SQLite Backups
  listBackups: () => request<BackupListResponse>('/backups'),
  createBackup: (prune = true) =>
    request<BackupCreateResponse>('/backups', { method: 'POST', body: { prune } }),
  verifyBackup: (filename: string) =>
    request<BackupVerifyResponse>(`/backups/${encodeURIComponent(filename)}/verify`, {
      method: 'POST',
    }),
  deleteBackup: (filename: string) =>
    request<void>(`/backups/${encodeURIComponent(filename)}`, { method: 'DELETE' }),

  // M6: Portable JSON & CSV ZIP Export
  downloadExport: async (
    format: ExportFormat,
    includePrivate = false,
    confirmPrivate = false,
  ): Promise<{ blob: Blob; filename: string }> => {
    const runFetch = async (skipRefresh: boolean): Promise<{ blob: Blob; filename: string }> => {
      const browserOffline = typeof navigator !== 'undefined' && navigator.onLine === false;
      if (apiOfflineMode || browserOffline) {
        throw new ApiError({
          status: 0,
          code: 'OFFLINE_READ_ONLY',
          message: 'You are offline. Reconnect to the local SANKALPA server to export data.',
        });
      }
      const qs = new URLSearchParams({
        format,
        include_private: String(includePrivate),
        confirm_private: String(confirmPrivate),
      });
      const headers = new Headers({ 'X-Requested-With': CSRF_HEADER_VALUE });
      const tokenUsed = inMemoryAccessToken;
      if (tokenUsed) {
        headers.set('Authorization', `Bearer ${tokenUsed}`);
      }
      const response = await fetch(`${API_BASE_URL}/export?${qs.toString()}`, {
        method: 'GET',
        credentials: 'include',
        headers,
      });
      if (response.status === 401 && !skipRefresh) {
        if (inMemoryAccessToken && inMemoryAccessToken !== tokenUsed) {
          return runFetch(true);
        }
        const refreshed = await performSilentRefresh();
        if (refreshed) {
          return runFetch(true);
        }
        onSessionExpiredCallback?.();
      }
      if (!response.ok) {
        throw await parseErrorResponse(response);
      }
      const disposition = response.headers.get('Content-Disposition') ?? '';
      const match = /filename="([^"]+)"/.exec(disposition);
      const fallbackExt = format === 'json' ? 'json' : 'zip';
      const filename = match?.[1] ?? `sankalpa-export.${fallbackExt}`;
      const blob = await response.blob();
      return { blob, filename };
    };
    return runFetch(false);
  },

  // M6: Account Self-Service
  changePassword: (payload: ChangePasswordRequest) =>
    request<ChangePasswordResponse>('/auth/change-password', { method: 'POST', body: payload }),
  listSessions: () => request<SessionPublic[]>('/auth/sessions'),
  revokeSession: (sessionId: string) =>
    request<void>(`/auth/sessions/${encodeURIComponent(sessionId)}`, { method: 'DELETE' }),
  revokeOtherSessions: () =>
    request<RevokeOtherSessionsResponse>('/auth/sessions/revoke-others', { method: 'POST' }),
  deleteAccount: (payload: DeleteAccountRequest) =>
    request<void>('/account', { method: 'DELETE', body: payload }),
};
