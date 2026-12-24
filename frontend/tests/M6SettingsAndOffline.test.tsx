import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router';
import { AppShell } from '../src/app/layout/AppShell';
import { AuthProvider } from '../src/app/providers/AuthProvider';
import { SettingsPage } from '../src/features/settings/SettingsPage';
import {
  apiClient,
  setAccessToken,
  setApiOfflineMode,
  type BackupRecord,
  type SessionPublic,
  type SettingsRead,
} from '../src/lib/apiClient';
import { READONLY_API_CACHE_NAME, purgeReadOnlyApiCache } from '../src/lib/offlineCache';

const MOCK_SETTINGS: SettingsRead = {
  user_id: '11111111-1111-1111-1111-111111111111',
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
  updated_at_utc: '2026-12-23T00:00:00Z',
  version: 1,
};

const MOCK_BACKUP: BackupRecord = {
  filename: 'sankalpa_backup_20261223T120000Z.db',
  created_at_utc: '2026-12-23T12:00:00Z',
  size_bytes: 131072,
  sha256: 'abcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567890',
  schema_revision: '0004_gamification_events',
  sha256_ok: true,
  quick_check_ok: true,
  foreign_key_check_ok: true,
  file_exists: true,
  trigger: 'manual',
  last_verified_at_utc: '2026-12-23T12:00:00Z',
};

const MOCK_SESSIONS: SessionPublic[] = [
  {
    id: 'sess-current',
    is_current: true,
    user_agent: 'Mozilla/5.0 Chrome/159.0',
    ip_address: '127.0.0.1',
    created_at_utc: '2026-12-23T10:00:00Z',
    last_used_at_utc: '2026-12-23T12:00:00Z',
    expires_at_utc: '2027-01-06T10:00:00Z',
  },
  {
    id: 'sess-other',
    is_current: false,
    user_agent: 'Mozilla/5.0 Firefox/135.0',
    ip_address: '127.0.0.1',
    created_at_utc: '2026-12-22T10:00:00Z',
    last_used_at_utc: '2026-12-22T15:00:00Z',
    expires_at_utc: '2027-01-05T10:00:00Z',
  },
];

function mockSettingsPage() {
  vi.spyOn(apiClient, 'getSetupStatus').mockResolvedValue({ initialized: true });
  vi.spyOn(apiClient, 'refresh').mockResolvedValue(null);
  vi.spyOn(apiClient, 'getSettings').mockResolvedValue(MOCK_SETTINGS);
  vi.spyOn(apiClient, 'listBackups').mockResolvedValue({
    backup_dir_label: './data/backups',
    retention: { daily: 14, monthly: 6 },
    latest_healthy_at_utc: MOCK_BACKUP.created_at_utc,
    total_size_bytes: MOCK_BACKUP.size_bytes,
    backups: [MOCK_BACKUP],
    warning: null,
  });
  vi.spyOn(apiClient, 'listSessions').mockResolvedValue(MOCK_SESSIONS);
}

afterEach(() => {
  setApiOfflineMode(false);
  setAccessToken(null);
  vi.restoreAllMocks();
});

describe('M6 Settings, Backup/Export, Account Security & Offline Read-Only', () => {
  it('renders non-nested forms, backups table, CLI restore box, and private export confirmation', async () => {
    const user = userEvent.setup();
    mockSettingsPage();
    const createSpy = vi.spyOn(apiClient, 'createBackup').mockResolvedValue({
      backup: MOCK_BACKUP,
      pruned_count: 0,
    });
    const verifySpy = vi.spyOn(apiClient, 'verifyBackup').mockResolvedValue({
      filename: MOCK_BACKUP.filename,
      exists: true,
      sha256_match: true,
      quick_check_ok: true,
      foreign_key_check_ok: true,
      verified_at_utc: '2026-12-23T12:05:00Z',
      error: null,
    });
    const exportSpy = vi.spyOn(apiClient, 'downloadExport').mockResolvedValue({
      blob: new Blob(['{}'], { type: 'application/json' }),
      filename: 'sankalpa-export.json',
    });

    const { container } = render(
      <MemoryRouter>
        <AuthProvider>
          <SettingsPage />
        </AuthProvider>
      </MemoryRouter>,
    );

    expect(await screen.findByText('Online SQLite Backups')).toBeInTheDocument();
    expect(screen.getByText('CLI-Only Restore')).toBeInTheDocument();
    expect(screen.getByText('Android Sync & Devices')).toBeInTheDocument();
    expect(screen.getByText('M8')).toBeInTheDocument();

    // Ensure ZERO nested <form> elements exist in Settings
    const forms = container.querySelectorAll('form');
    forms.forEach((form) => {
      expect(form.querySelector('form')).toBeNull();
    });

    await user.click(screen.getByRole('button', { name: 'Create Backup' }));
    await waitFor(() => expect(createSpy).toHaveBeenCalledTimes(1));

    await user.click(screen.getByRole('button', { name: 'Verify' }));
    await waitFor(() => expect(verifySpy).toHaveBeenCalledWith(MOCK_BACKUP.filename));

    // Check private export requires explicit confirmation modal
    const privCheckbox = screen.getByRole('checkbox', {
      name: /Include ordinary private trackers/i,
    });
    await user.click(privCheckbox);
    await user.click(screen.getByRole('button', { name: 'Download JSON' }));
    const confirmDialog = await screen.findByRole('dialog', {
      name: 'Confirm private tracker export',
    });
    expect(exportSpy).not.toHaveBeenCalled();

    const originalCreateObjectURL = URL.createObjectURL;
    const originalRevokeObjectURL = URL.revokeObjectURL;
    URL.createObjectURL = vi.fn(() => 'blob:mock-export');
    URL.revokeObjectURL = vi.fn();
    try {
      await user.click(within(confirmDialog).getByRole('button', { name: 'Confirm & Download' }));
      await waitFor(() => expect(exportSpy).toHaveBeenCalledWith('json', true, true));
    } finally {
      URL.createObjectURL = originalCreateObjectURL;
      URL.revokeObjectURL = originalRevokeObjectURL;
    }
  });

  it('supports session revocation, change-password validation, and SQLite erasure modal disclosure', async () => {
    const user = userEvent.setup();
    mockSettingsPage();
    const revokeSpy = vi.spyOn(apiClient, 'revokeSession').mockResolvedValue(undefined);
    const revokeOthersSpy = vi
      .spyOn(apiClient, 'revokeOtherSessions')
      .mockResolvedValue({ revoked_count: 1 });

    render(
      <MemoryRouter>
        <AuthProvider>
          <SettingsPage />
        </AuthProvider>
      </MemoryRouter>,
    );

    expect(await screen.findByText('Current')).toBeInTheDocument();
    expect(screen.getByText('Firefox')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Revoke' }));
    await waitFor(() => expect(revokeSpy).toHaveBeenCalledWith('sess-other'));

    await user.click(screen.getByRole('button', { name: 'Sign out all other sessions' }));
    await waitFor(() => expect(revokeOthersSpy).toHaveBeenCalledTimes(1));

    // Change password inline mismatch check
    await user.type(screen.getByLabelText('Current password'), 'OldPass12345!');
    await user.type(screen.getByLabelText('New password'), 'NewPass12345!');
    await user.type(screen.getByLabelText('Confirm new password'), 'DifferentPass1!');
    await user.click(screen.getByRole('button', { name: 'Update Password' }));
    expect(await screen.findByText('New passwords do not match.')).toBeInTheDocument();

    // Open Delete Account modal and confirm SQLite erasure notice is clearly visible
    await user.click(screen.getByRole('button', { name: 'Delete Account' }));
    const modal = await screen.findByRole('dialog', { name: 'Delete Account Permanently' });
    expect(within(modal).getByText(/SQLite Data-Erasure & Backup Notice/i)).toBeInTheDocument();
    expect(
      within(modal).getByText(/does not guarantee cryptographic or forensic erasure/i),
    ).toBeInTheDocument();
    expect(within(modal).getByText(/backend\/data\/backups\//i)).toBeInTheDocument();
  });

  it('blocks mutations when offline with OFFLINE_READ_ONLY and renders offline banner', async () => {
    setApiOfflineMode(true);
    setAccessToken('tok');
    const fetchSpy = vi.spyOn(globalThis, 'fetch');

    await expect(apiClient.createWorkspace({ name: 'Test', slug: 'test' })).rejects.toMatchObject({
      code: 'OFFLINE_READ_ONLY',
      status: 0,
    });
    expect(fetchSpy).not.toHaveBeenCalled();

    vi.spyOn(apiClient, 'listWorkspaces').mockResolvedValue([]);
    vi.spyOn(apiClient, 'listTrackers').mockResolvedValue([]);
    vi.spyOn(apiClient, 'getSettings').mockRejectedValue(new Error('offline'));

    render(
      <MemoryRouter initialEntries={['/']}>
        <Routes>
          <Route element={<AppShell userDisplayName="Owner" connectionStatus="offline" />}>
            <Route path="/" element={<div>Dashboard</div>} />
          </Route>
        </Routes>
      </MemoryRouter>,
    );

    expect(screen.getByText('Offline (Read-Only)')).toBeInTheDocument();
    expect(
      screen.getByText(/Offline — Read-Only Mode\. Viewing previously cached data/i),
    ).toBeInTheDocument();
  });

  it('purges sankalpa-readonly-api-v1 cache cleanly', async () => {
    const deleteMock = vi.fn().mockResolvedValue(true);
    const originalCaches = (window as { caches?: CacheStorage }).caches;
    Object.defineProperty(window, 'caches', {
      configurable: true,
      writable: true,
      value: { delete: deleteMock },
    });
    try {
      await purgeReadOnlyApiCache();
      expect(deleteMock).toHaveBeenCalledWith(READONLY_API_CACHE_NAME);
    } finally {
      Object.defineProperty(window, 'caches', {
        configurable: true,
        writable: true,
        value: originalCaches,
      });
    }
  });
});
