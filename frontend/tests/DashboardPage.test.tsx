import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import { ScoreRing } from '../src/components/ScoreRing';
import { DashboardPage } from '../src/features/dashboard/DashboardPage';
import { apiClient } from '../src/lib/apiClient';
import type { DashboardTodayRead } from '../src/lib/platformTypes';

const MOCK_TODAY: DashboardTodayRead = {
  today: '2026-12-23',
  timezone: 'Asia/Kolkata',
  week_start_day: 1,
  widgets: [
    {
      id: 'w1',
      user_id: 'u1',
      widget_type: 'score_ring',
      title_override: null,
      config_json: {},
      is_pinned: false,
      size: 'md',
      sort_order: 0,
      created_at_utc: '',
      updated_at_utc: '',
      version: 1,
    },
    {
      id: 'w2',
      user_id: 'u1',
      widget_type: 'streak_xp',
      title_override: null,
      config_json: {},
      is_pinned: false,
      size: 'sm',
      sort_order: 1,
      created_at_utc: '',
      updated_at_utc: '',
      version: 1,
    },
  ],
  today_summary: {
    total_standard_trackers: 0,
    scheduled_today: 0,
    logged_today: 0,
    complete_today: 0,
    partial_today: 0,
    missed_today: 0,
    unlogged_today: 0,
    total_entries_today: 0,
    overall_mark: null,
    flags: null,
  },
  tracker_snapshots: {},
  workspace_snapshots: {},
  overall_streak: {
    current_active_streak_days: 4,
    active_days_last_30d: 12,
    total_entries_last_30d: 25,
  },
  recent_heatmap: [],
  tracker_heatmaps: {},
  recent_notes: [],
};

afterEach(() => {
  vi.restoreAllMocks();
});

describe('DashboardPage', () => {
  it('displays clean onboarding choices instead of synthetic 10-category sample data', async () => {
    vi.spyOn(apiClient, 'getDashboardToday').mockResolvedValue(MOCK_TODAY);

    render(
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>,
    );

    expect(await screen.findByText(/Welcome to your calm command centre/i)).toBeInTheDocument();
    expect(screen.getAllByRole('button', { name: 'Add Tracker' }).length).toBeGreaterThanOrEqual(1);
    expect(
      screen.getAllByRole('button', { name: 'Create Workspace' }).length,
    ).toBeGreaterThanOrEqual(1);
    expect(screen.getByRole('link', { name: 'Browse Templates' })).toHaveAttribute(
      'href',
      '/trackers?tab=templates',
    );
    expect(screen.queryByText(/SAMPLE DATA/i)).not.toBeInTheDocument();
    expect(screen.getByText('4d')).toBeInTheDocument();
  });

  it('supports customize mode: pin, resize, reorder, and restore defaults', async () => {
    const user = userEvent.setup();
    vi.spyOn(apiClient, 'getDashboardToday').mockResolvedValue(MOCK_TODAY);
    const updSpy = vi
      .spyOn(apiClient, 'updateDashboardWidget')
      .mockResolvedValue({ ...MOCK_TODAY.widgets[0]!, version: 2, is_pinned: true });
    const reorderSpy = vi
      .spyOn(apiClient, 'reorderDashboardWidgets')
      .mockResolvedValue(MOCK_TODAY.widgets);
    const resetSpy = vi
      .spyOn(apiClient, 'resetDashboardWidgets')
      .mockResolvedValue(MOCK_TODAY.widgets);

    render(
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>,
    );

    await screen.findByText('Daily Progress');
    await user.click(screen.getByRole('button', { name: 'Customize' }));
    await user.click(screen.getByRole('button', { name: 'Pin Daily Progress' }));
    await waitFor(() => {
      expect(updSpy).toHaveBeenCalledWith('w1', { version: 1, is_pinned: true });
    });

    await user.click(screen.getByRole('button', { name: 'Set Daily Progress size to LG' }));
    await waitFor(() => {
      expect(updSpy).toHaveBeenCalledWith('w1', { version: 1, size: 'lg' });
    });

    await user.click(screen.getByRole('button', { name: 'Move Daily Progress down' }));
    await waitFor(() => {
      expect(reorderSpy).toHaveBeenCalledWith(['w2', 'w1']);
    });

    await user.click(screen.getByRole('button', { name: 'Restore Defaults' }));
    await waitFor(() => {
      expect(resetSpy).toHaveBeenCalledTimes(1);
    });
  });

  it('renders In Progress state cleanly when fewer than 5 categories are logged', () => {
    render(<ScoreRing score={null} loggedCount={3} />);
    expect(screen.getByText('—')).toBeInTheDocument();
    expect(screen.getByText('In Progress')).toBeInTheDocument();
    expect(screen.getByText(/3\/10/)).toBeInTheDocument();
  });
});
