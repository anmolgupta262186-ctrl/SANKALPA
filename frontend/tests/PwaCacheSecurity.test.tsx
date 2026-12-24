import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import { App } from '../src/app/App';
import { AuthProvider, useAuth } from '../src/app/providers/AuthProvider';
import { BackupExportSection } from '../src/features/settings/BackupExportSection';
import { SettingsPage } from '../src/features/settings/SettingsPage';
import {
  apiClient,
  getAccessToken,
  setAccessToken,
  type AuthTokenResponse,
  type BackupRecord,
  type SettingsRead,
  type UserPublic,
} from '../src/lib/apiClient';
import { READONLY_API_CACHE_NAME, purgeCachedScoringResponses } from '../src/lib/offlineCache';
import { isNetworkOnlyApiRequest, isReadOnlyCacheableApiRequest } from '../src/lib/pwaCacheRules';

const USER_A: UserPublic = {
  id: 'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa',
  email: 'a@example.com',
  display_name: 'Account A',
  role: 'user',
  is_active: true,
  last_login_at_utc: '2026-12-24T00:00:00Z',
  created_at_utc: '2026-12-24T00:00:00Z',
};

const USER_B: UserPublic = {
  id: 'bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb',
  email: 'b@example.com',
  display_name: 'Account B',
  role: 'user',
  is_active: true,
  last_login_at_utc: '2026-12-24T00:00:00Z',
  created_at_utc: '2026-12-24T00:00:00Z',
};

const AUTH_A: AuthTokenResponse = {
  access_token: 'token-a',
  token_type: 'bearer',
  expires_in: 900,
  user: USER_A,
};

const AUTH_B: AuthTokenResponse = {
  access_token: 'token-b',
  token_type: 'bearer',
  expires_in: 900,
  user: USER_B,
};

const BASE_SETTINGS: SettingsRead = {
  user_id: USER_A.id,
  display_name: USER_A.display_name,
  email: USER_A.email,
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
      junk_meals_max: 0,
    },
    fitness_activity: { workout_target_minutes: 45, steps_target: 8000 },
    sleep_recovery: {
      sleep_target_minutes: 450,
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
  updated_at_utc: '2026-12-24T00:00:00Z',
  version: 1,
};

function installMockCaches() {
  const store = new Map<string, Map<string, Response>>();
  const deleteCache = vi.fn(async (name: string) => store.delete(name));
  const openCache = vi.fn(async (name: string) => {
    let entries = store.get(name);
    if (!entries) {
      entries = new Map<string, Response>();
      store.set(name, entries);
    }
    return {
      keys: async () => Array.from(entries.keys()).map((u) => new Request(u)),
      delete: async (req: RequestInfo | URL) => {
        const key = req instanceof Request ? req.url : String(req);
        return entries.delete(key);
      },
      put: async (req: RequestInfo | URL, resp: Response) => {
        const key = req instanceof Request ? req.url : String(req);
        entries.set(key, resp);
      },
    } as unknown as Cache;
  });

  const originalCaches = (window as { caches?: CacheStorage }).caches;
  Object.defineProperty(window, 'caches', {
    configurable: true,
    writable: true,
    value: {
      delete: deleteCache,
      open: openCache,
    },
  });

  return {
    store,
    deleteCache,
    openCache,
    seedEntry(path: string, body = '{}') {
      const fullUrl = new URL(path, window.location.origin).toString();
      let entries = store.get(READONLY_API_CACHE_NAME);
      if (!entries) {
        entries = new Map<string, Response>();
        store.set(READONLY_API_CACHE_NAME, entries);
      }
      entries.set(fullUrl, new Response(body, { status: 200 }));
    },
    hasEntry(path: string) {
      const fullUrl = new URL(path, window.location.origin).toString();
      return store.get(READONLY_API_CACHE_NAME)?.has(fullUrl) ?? false;
    },
    restore() {
      Object.defineProperty(window, 'caches', {
        configurable: true,
        writable: true,
        value: originalCaches,
      });
    },
  };
}

afterEach(() => {
  setAccessToken(null);
  vi.restoreAllMocks();
  window.history.pushState({}, '', '/');
});

describe('H-1: PWA Cache Isolation & Scoring Cache Purge', () => {
  it('purges read-only API cache when bootstrap discovers expired/revoked session', async () => {
    const mockCaches = installMockCaches();
    mockCaches.seedEntry('/api/v1/workspaces');
    vi.spyOn(apiClient, 'getSetupStatus').mockResolvedValue({ initialized: true });
    vi.spyOn(apiClient, 'refresh').mockResolvedValue(null);

    try {
      render(<App />);
      expect(await screen.findByText('Sign in to your local workspace')).toBeInTheDocument();
      expect(mockCaches.deleteCache).toHaveBeenCalledWith(READONLY_API_CACHE_NAME);
      expect(mockCaches.hasEntry('/api/v1/workspaces')).toBe(false);
    } finally {
      mockCaches.restore();
    }
  });

  it('purges read-only API cache when bootstrap discovers uninitialized setup', async () => {
    const mockCaches = installMockCaches();
    mockCaches.seedEntry('/api/v1/workspaces');
    vi.spyOn(apiClient, 'getSetupStatus').mockResolvedValue({ initialized: false });

    try {
      render(<App />);
      expect(await screen.findByText('Welcome to SANKALPA')).toBeInTheDocument();
      expect(mockCaches.deleteCache).toHaveBeenCalledWith(READONLY_API_CACHE_NAME);
      expect(mockCaches.hasEntry('/api/v1/workspaces')).toBe(false);
    } finally {
      mockCaches.restore();
    }
  });

  it('purges cache BEFORE login and setup establish a new session, preventing account leakage', async () => {
    const mockCaches = installMockCaches();
    const order: string[] = [];
    const origDelete = mockCaches.deleteCache.getMockImplementation()!;
    mockCaches.deleteCache.mockImplementation(async (name: string) => {
      order.push(`purge:token=${getAccessToken() ?? 'null'}`);
      return origDelete(name);
    });

    vi.spyOn(apiClient, 'getSetupStatus').mockResolvedValue({ initialized: true });
    vi.spyOn(apiClient, 'refresh').mockResolvedValue(null);
    vi.spyOn(apiClient, 'login').mockResolvedValue(AUTH_B);
    vi.spyOn(apiClient, 'runSetup').mockResolvedValue(AUTH_A);

    function Harness() {
      const { status, user, login, setup } = useAuth();
      return (
        <div>
          <div data-testid="state">{`${status}:${user?.display_name ?? 'none'}`}</div>
          <button
            type="button"
            onClick={() => {
              mockCaches.seedEntry('/api/v1/workspaces', '{"owner":"A"}');
              void login({ email: USER_B.email, password: 'Password123!' });
            }}
          >
            DoLogin
          </button>
          <button
            type="button"
            onClick={() => {
              mockCaches.seedEntry('/api/v1/trackers', '{"owner":"stale"}');
              void setup({
                email: USER_A.email,
                display_name: USER_A.display_name,
                password: 'Password123!',
                timezone: 'UTC',
                currency: 'USD',
                week_start_day: 1,
              });
            }}
          >
            DoSetup
          </button>
        </div>
      );
    }

    const user = userEvent.setup();
    try {
      render(
        <AuthProvider>
          <Harness />
        </AuthProvider>,
      );

      expect(await screen.findByTestId('state')).toHaveTextContent('unauthenticated:none');
      order.length = 0;

      // Account B login purges Account A's cached data BEFORE access token is set
      await user.click(screen.getByRole('button', { name: 'DoLogin' }));
      expect(await screen.findByTestId('state')).toHaveTextContent('authenticated:Account B');
      expect(order).toContain('purge:token=null');
      expect(mockCaches.hasEntry('/api/v1/workspaces')).toBe(false);

      // Setup also purges any stale cache BEFORE setting access token
      setAccessToken(null);
      order.length = 0;
      await user.click(screen.getByRole('button', { name: 'DoSetup' }));
      expect(await screen.findByTestId('state')).toHaveTextContent('authenticated:Account A');
      expect(order).toContain('purge:token=null');
      expect(mockCaches.hasEntry('/api/v1/trackers')).toBe(false);
    } finally {
      mockCaches.restore();
    }
  });

  it('purges cached scoring and dashboard/today responses when hide_private_mode is enabled', async () => {
    const mockCaches = installMockCaches();
    mockCaches.seedEntry('/api/v1/scoring/daily/2026-12-24');
    mockCaches.seedEntry('/api/v1/scoring/range?from=2026-12-01&to=2026-12-24');
    mockCaches.seedEntry('/api/v1/scoring/formulas');
    mockCaches.seedEntry('/api/v1/dashboard/today');
    mockCaches.seedEntry('/api/v1/workspaces');

    try {
      await purgeCachedScoringResponses();
      expect(mockCaches.hasEntry('/api/v1/scoring/daily/2026-12-24')).toBe(false);
      expect(mockCaches.hasEntry('/api/v1/scoring/range?from=2026-12-01&to=2026-12-24')).toBe(
        false,
      );
      expect(mockCaches.hasEntry('/api/v1/scoring/formulas')).toBe(false);
      expect(mockCaches.hasEntry('/api/v1/dashboard/today')).toBe(false);
      // Non-scoring cache entry stays intact
      expect(mockCaches.hasEntry('/api/v1/workspaces')).toBe(true);
    } finally {
      mockCaches.restore();
    }
  });

  it('triggers scoring cache purge when enabling hide_private_mode in SettingsPage', async () => {
    const mockCaches = installMockCaches();
    vi.spyOn(apiClient, 'getSetupStatus').mockResolvedValue({ initialized: true });
    vi.spyOn(apiClient, 'refresh').mockResolvedValue(AUTH_A);
    vi.spyOn(apiClient, 'getSettings').mockResolvedValue(BASE_SETTINGS);
    vi.spyOn(apiClient, 'updateSettings').mockResolvedValue({
      ...BASE_SETTINGS,
      hide_private_mode: true,
      version: 2,
    });
    vi.spyOn(apiClient, 'listBackups').mockResolvedValue({
      backup_dir_label: './data/backups',
      retention: { daily: 14, monthly: 6 },
      latest_healthy_at_utc: null,
      total_size_bytes: 0,
      backups: [],
      warning: null,
    });
    vi.spyOn(apiClient, 'listSessions').mockResolvedValue([]);

    const user = userEvent.setup();
    try {
      render(
        <MemoryRouter>
          <AuthProvider>
            <SettingsPage />
          </AuthProvider>
        </MemoryRouter>,
      );

      const toggle = await screen.findByRole('checkbox', { name: /Hide Private Mode/i });
      // Seed cache entries after authenticated SettingsPage loads
      mockCaches.seedEntry('/api/v1/scoring/daily/2026-12-24');
      mockCaches.seedEntry('/api/v1/dashboard/today');
      mockCaches.seedEntry('/api/v1/workspaces');

      await user.click(toggle);
      await user.click(screen.getByRole('button', { name: 'Save Changes' }));

      await waitFor(() => {
        expect(mockCaches.hasEntry('/api/v1/scoring/daily/2026-12-24')).toBe(false);
        expect(mockCaches.hasEntry('/api/v1/dashboard/today')).toBe(false);
      });
      expect(mockCaches.hasEntry('/api/v1/workspaces')).toBe(true);
    } finally {
      mockCaches.restore();
    }
  });
});

describe('M-4: Service Worker Private-Query Filtering', () => {
  function makeArgs(pathAndQuery: string, method = 'GET') {
    const url = new URL(pathAndQuery, 'http://127.0.0.1:8000');
    const request = new Request(url.toString(), { method });
    return { url, request };
  }

  it.each([
    'include_private=true',
    'include_private=True',
    'include_private=TRUE',
    'include_private=1',
    'include_private=yes',
    'include_private=Yes',
    'include_private=on',
    'include_private=ON',
    'include_private=t',
    'include_private=y',
    'include_private=%20true%20',
    'INCLUDE_PRIVATE=1',
    'include_private=false&include_private=1',
    'visibility=private',
    'visibility=PRIVATE',
    'visibility=Private',
    'visibility=%20private%20',
    'VISIBILITY=private',
    'visibility=standard&visibility=PRIVATE',
  ])('blocks private query variant from caching: ?%s', (query) => {
    const args = makeArgs(`/api/v1/trackers?${query}`);
    expect(isNetworkOnlyApiRequest(args)).toBe(true);
    expect(isReadOnlyCacheableApiRequest(args)).toBe(false);
  });

  it.each([
    '/api/v1/trackers',
    '/api/v1/trackers?include_private=false',
    '/api/v1/trackers?include_private=0',
    '/api/v1/trackers?include_private=no',
    '/api/v1/trackers?visibility=standard',
    '/api/v1/dashboard/today',
    '/api/v1/scoring/daily/2026-12-24',
  ])('allows safe non-private read-only GET: %s', (pathAndQuery) => {
    const args = makeArgs(pathAndQuery);
    expect(isNetworkOnlyApiRequest(args)).toBe(false);
    expect(isReadOnlyCacheableApiRequest(args)).toBe(true);
  });
});

describe('M-1 & L-4: Backup Health Badge Rendering', () => {
  it('shows Hash Mismatch instead of OK when sha256_ok is false, and Missing when file_exists is false', async () => {
    const tampered: BackupRecord = {
      filename: 'sankalpa_backup_20261224T010000Z.db',
      created_at_utc: '2026-12-24T01:00:00Z',
      size_bytes: 65536,
      sha256: '1111111111111111111111111111111111111111111111111111111111111111',
      schema_revision: '0004_gamification_events',
      sha256_ok: false,
      quick_check_ok: true,
      foreign_key_check_ok: true,
      file_exists: true,
      trigger: 'manual',
      last_verified_at_utc: '2026-12-24T01:05:00Z',
    };
    const missing: BackupRecord = {
      ...tampered,
      filename: 'sankalpa_backup_20261223T010000Z.db',
      sha256_ok: true,
      size_bytes: 0,
      file_exists: false,
    };

    vi.spyOn(apiClient, 'getSetupStatus').mockResolvedValue({ initialized: true });
    vi.spyOn(apiClient, 'refresh').mockResolvedValue(null);
    vi.spyOn(apiClient, 'listBackups').mockResolvedValue({
      backup_dir_label: './data/backups',
      retention: { daily: 14, monthly: 6 },
      latest_healthy_at_utc: null,
      total_size_bytes: 65536,
      backups: [tampered, missing],
      warning: null,
    });

    render(
      <MemoryRouter>
        <AuthProvider>
          <BackupExportSection />
        </AuthProvider>
      </MemoryRouter>,
    );

    expect(await screen.findByText('Hash Mismatch')).toBeInTheDocument();
    expect(screen.getByText('Missing')).toBeInTheDocument();
    expect(screen.queryByText('OK')).not.toBeInTheDocument();
  });
});
