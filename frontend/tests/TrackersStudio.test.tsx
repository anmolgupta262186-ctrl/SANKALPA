import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import { PlatformProvider } from '../src/app/providers/PlatformProvider';
import { TrackersStudioPage } from '../src/features/trackers/TrackersStudioPage';
import { apiClient } from '../src/lib/apiClient';

afterEach(() => {
  vi.restoreAllMocks();
});

describe('TrackersStudioPage', () => {
  it('hides Private tab when hide_private_mode is enabled', async () => {
    vi.spyOn(apiClient, 'listWorkspaces').mockResolvedValue([]);
    vi.spyOn(apiClient, 'listTrackers').mockResolvedValue([]);
    vi.spyOn(apiClient, 'getSettings').mockResolvedValue({
      user_id: 'u1',
      display_name: 'Owner',
      email: 'o@example.com',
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
      hide_private_mode: true,
      vault_enabled: false,
      vault_autolock_seconds: 300,
      vault_include_restraint_signal: false,
      updated_at_utc: '2026-12-21T00:00:00Z',
      version: 1,
    });

    render(
      <MemoryRouter>
        <PlatformProvider
          refreshToken={0}
          onOpenAddTracker={vi.fn()}
          onOpenCreateWorkspace={vi.fn()}
        >
          <TrackersStudioPage />
        </PlatformProvider>
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(screen.getByRole('tab', { name: 'Active' })).toBeInTheDocument();
    });
    expect(screen.queryByRole('tab', { name: 'Private' })).not.toBeInTheDocument();
    vi.spyOn(apiClient, 'listTemplates').mockResolvedValue([]);
    await userEvent.setup().click(screen.getByRole('tab', { name: 'Templates' }));
    await waitFor(() => {
      expect(screen.getByRole('tab', { name: 'Templates' })).toHaveAttribute(
        'aria-selected',
        'true',
      );
    });
  });
});
