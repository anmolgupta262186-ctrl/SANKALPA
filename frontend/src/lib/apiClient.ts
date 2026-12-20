import { ApiError } from './errors';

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
  scoring_missing_policy?: MissingPolicy;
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

// Access token lives strictly in JS memory — never localStorage or sessionStorage.
let inMemoryAccessToken: string | null = null;
let refreshInFlight: Promise<AuthTokenResponse | null> | null = null;
let onSessionExpiredCallback: (() => void) | null = null;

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
};
