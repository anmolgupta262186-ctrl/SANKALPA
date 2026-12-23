import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import { AuthProvider } from '../src/app/providers/AuthProvider';
import { SettingsPage } from '../src/features/settings/SettingsPage';
import { apiClient, type SettingsRead } from '../src/lib/apiClient';
import { ApiError } from '../src/lib/errors';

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
  active_formula_version: 'v1.0.0',
  scoring_missing_policy: 'normalize_active',
  scoring_min_coverage_pct: '50.00',
  hide_private_mode: false,
  vault_enabled: false,
  vault_autolock_seconds: 300,
  vault_include_restraint_signal: false,
  updated_at_utc: '2026-12-21T00:00:00Z',
  version: 1,
};

function renderSettings() {
  return render(
    <MemoryRouter>
      <AuthProvider>
        <SettingsPage />
      </AuthProvider>
    </MemoryRouter>,
  );
}

afterEach(() => {
  vi.restoreAllMocks();
});

describe('SettingsPage', () => {
  it('shows collapsed legacy targets, sticky Save/Discard bar on edit, Discard reset, and saves', async () => {
    const user = userEvent.setup();
    vi.spyOn(apiClient, 'getSetupStatus').mockResolvedValue({ initialized: true });
    vi.spyOn(apiClient, 'refresh').mockResolvedValue(null);
    vi.spyOn(apiClient, 'getSettings').mockResolvedValue(MOCK_SETTINGS);
    const updateSpy = vi
      .spyOn(apiClient, 'updateSettings')
      .mockResolvedValue({ ...MOCK_SETTINGS, version: 2 });

    renderSettings();
    expect(screen.getByLabelText('Loading settings')).toBeInTheDocument();

    const accordionBtn = await screen.findByRole('button', {
      name: /Legacy v1\.0\.0 \/ Starter Default Targets/i,
    });
    expect(accordionBtn).toHaveAttribute('aria-expanded', 'false');
    await user.click(accordionBtn);
    expect(accordionBtn).toHaveAttribute('aria-expanded', 'true');

    const studyInput = await screen.findByLabelText('Target (min/day)');
    expect(studyInput).toHaveValue(240);
    expect(
      screen.queryByRole('region', { name: 'Unsaved settings changes' }),
    ).not.toBeInTheDocument();
    expect(screen.getByText(/Host disk notice \(R-06\)/i)).toBeInTheDocument();

    // Edit triggers sticky dirty bar; Discard restores
    await user.clear(studyInput);
    await user.type(studyInput, '300');
    const dirtyBar = await screen.findByRole('region', { name: 'Unsaved settings changes' });
    expect(dirtyBar).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Discard Changes' }));
    expect(studyInput).toHaveValue(240);
    expect(
      screen.queryByRole('region', { name: 'Unsaved settings changes' }),
    ).not.toBeInTheDocument();

    // Edit again and save
    await user.clear(studyInput);
    await user.type(studyInput, '300');
    await user.click(screen.getByRole('button', { name: 'Save Changes' }));

    await waitFor(() => {
      expect(updateSpy).toHaveBeenCalledTimes(1);
    });
    const sentPayload = updateSpy.mock.calls[0]?.[0];
    expect(sentPayload?.version).toBe(1);
    expect(sentPayload?.scoring_min_coverage_pct).toBe('50.00');
    expect(sentPayload?.targets_json?.study_productivity.study_target_minutes).toBe(300);
    expect(await screen.findByText('Saved')).toBeInTheDocument();
  });

  it('validates minimum coverage percentage inline', async () => {
    const user = userEvent.setup();
    vi.spyOn(apiClient, 'getSetupStatus').mockResolvedValue({ initialized: true });
    vi.spyOn(apiClient, 'refresh').mockResolvedValue(null);
    vi.spyOn(apiClient, 'getSettings').mockResolvedValue(MOCK_SETTINGS);

    renderSettings();
    const covInput = await screen.findByLabelText(/Minimum coverage % for valid day/i);
    expect(covInput).toHaveValue('50.00');
    await user.clear(covInput);
    await user.type(covInput, '120');
    await user.click(screen.getByRole('button', { name: 'Save Changes' }));
    expect(
      await screen.findByText(/Minimum coverage % must be between 0\.00 and 100\.00/i),
    ).toBeInTheDocument();
  });

  it('validates invalid hard cap inline and handles 409 version conflict', async () => {
    const user = userEvent.setup();
    vi.spyOn(apiClient, 'getSetupStatus').mockResolvedValue({ initialized: true });
    vi.spyOn(apiClient, 'refresh').mockResolvedValue(null);
    vi.spyOn(apiClient, 'getSettings').mockResolvedValue(MOCK_SETTINGS);
    vi.spyOn(apiClient, 'updateSettings').mockRejectedValue(
      new ApiError({
        status: 409,
        code: 'VERSION_CONFLICT',
        message: 'Settings were updated elsewhere. Reload and try again.',
        requestId: 'req_conflict_409',
      }),
    );

    renderSettings();
    await user.click(
      await screen.findByRole('button', { name: /Legacy v1\.0\.0 \/ Starter Default Targets/i }),
    );
    const limitInput = screen.getByLabelText('Limit (m)');
    await user.clear(limitInput);
    await user.type(limitInput, '200');
    await user.click(screen.getByRole('button', { name: 'Save Changes' }));
    expect(
      await screen.findByText(/hard cap must be greater than daily limit/i),
    ).toBeInTheDocument();

    // Restore valid limit (change display name slightly so form stays dirty) and verify 409 conflict
    await user.clear(limitInput);
    await user.type(limitInput, '60');
    const nameInput = screen.getByLabelText('Display name');
    await user.clear(nameInput);
    await user.type(nameInput, 'Owner Updated');
    await user.click(screen.getByRole('button', { name: 'Save Changes' }));
    expect(await screen.findByText('Version conflict detected')).toBeInTheDocument();
    expect(screen.getByText('Request ID: req_conflict_409')).toBeInTheDocument();
  });
});
