import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import { CalendarPage } from '../src/features/calendar/CalendarPage';
import { apiClient } from '../src/lib/apiClient';
import type {
  CalendarHeatmapRead,
  CalendarMonthRead,
  CalendarWeekRead,
  StatusPresetRead,
} from '../src/lib/platformTypes';

const PRESETS: StatusPresetRead[] = [
  {
    id: 'p-green',
    user_id: 'u1',
    status_key: 'green',
    label: 'On Track',
    status_kind: 'complete',
    color_token: '#10b981',
    sort_order: 0,
    is_default: true,
    is_archived: false,
    created_at_utc: '',
    updated_at_utc: '',
    version: 1,
  },
];

const MONTH_DATA: CalendarMonthRead = {
  year: 2026,
  month: 12,
  scope: 'overall',
  tracker_id: null,
  today: '2026-12-23',
  timezone: 'Asia/Kolkata',
  week_start_day: 1,
  days: [
    {
      record_date: '2026-12-01',
      status_key: 'unlogged',
      status_label: 'Unlogged',
      status_kind: 'unlogged',
      status_source: 'unlogged',
      status_color_token: '#1F2631',
      entry_count: 0,
      logged_tracker_count: 0,
      scheduled_tracker_count: 0,
      has_manual_mark: false,
      has_notes: false,
      is_rest_day: false,
      is_sick_or_travel_day: false,
      zero_spend_confirmed: false,
      manual_mark: null,
      computed_rating: null,
      rating_scale_max: null,
    },
  ],
};

const HEATMAP_2024: CalendarHeatmapRead = {
  year: 2024,
  is_leap_year: true,
  total_days: 2,
  week_start_day: 1,
  timezone: 'Asia/Kolkata',
  today: '2026-12-23',
  scope: 'overall',
  tracker_id: null,
  tracker_name: null,
  available_years: [2026, 2025, 2024],
  stats: {
    active_days: 1,
    complete_days: 1,
    partial_days: 0,
    missed_days: 0,
    exempt_days: 0,
    manual_mark_days: 0,
    unlogged_days: 1,
    total_entries: 2,
  },
  days: [
    {
      record_date: '2024-02-28',
      status_key: 'unlogged',
      status_label: 'Unlogged',
      status_kind: 'unlogged',
      status_source: 'unlogged',
      status_color_token: '#1F2631',
      intensity: 0,
      entry_count: 0,
      logged_tracker_count: 0,
      scheduled_tracker_count: 1,
      has_manual_mark: false,
      has_notes: false,
      is_rest_day: false,
      is_sick_or_travel_day: false,
    },
    {
      record_date: '2024-02-29',
      status_key: 'complete',
      status_label: 'On Track',
      status_kind: 'complete',
      status_source: 'entry',
      status_color_token: '#10b981',
      intensity: 4,
      entry_count: 2,
      logged_tracker_count: 1,
      scheduled_tracker_count: 1,
      has_manual_mark: false,
      has_notes: false,
      is_rest_day: false,
      is_sick_or_travel_day: false,
    },
  ],
};

const WEEK_DATA: CalendarWeekRead = {
  start_date: '2026-12-21',
  end_date: '2026-12-27',
  today: '2026-12-23',
  timezone: 'Asia/Kolkata',
  days: Array.from({ length: 7 }, (_, i) => ({
    record_date: `2026-12-${String(21 + i).padStart(2, '0')}`,
    day_of_week: i,
    is_today: i === 2,
    is_rest_day: false,
    is_sick_or_travel_day: false,
    overall_mark: null,
  })),
  rows: [
    {
      tracker_id: 't1',
      tracker_name: 'Deep Study',
      tracker_icon: 'book-open',
      tracker_color_token: 'emerald',
      tracking_mode: 'yes_no',
      entry_mode: 'single_daily',
      workspace_id: null,
      workspace_name: null,
      is_archived: false,
      week_logged_days: 1,
      week_complete_days: 1,
      week_total_entries: 1,
      cells: Array.from({ length: 7 }, (_, i) => ({
        record_date: `2026-12-${String(21 + i).padStart(2, '0')}`,
        is_scheduled: true,
        is_exempt: false,
        entry_count: i === 0 ? 1 : 0,
        aggregated_value: null,
        status_key: i === 0 ? 'achieved' : 'unlogged',
        status_label: i === 0 ? 'Achieved' : 'Unlogged',
        status_kind: i === 0 ? 'complete' : 'unlogged',
        status_source: i === 0 ? 'entry' : 'unlogged',
        status_color_token: i === 0 ? '#10b981' : '#1F2631',
        has_manual_mark: false,
        has_notes: false,
        computed_rating: null,
        rating_scale_max: null,
      })),
    },
  ],
};

afterEach(() => {
  vi.restoreAllMocks();
});

describe('CalendarPage', () => {
  it('supports marking an unlogged date from SelectedDayDetailPanel with zero trackers', async () => {
    const user = userEvent.setup();
    vi.spyOn(apiClient, 'getOverallMonth').mockResolvedValue(MONTH_DATA);
    vi.spyOn(apiClient, 'listStatusPresets').mockResolvedValue(PRESETS);
    vi.spyOn(apiClient, 'getDaySummaries').mockResolvedValue({
      record_date: '2026-12-01',
      flags: null,
      overall_mark: null,
      summaries: [],
    });
    const upsertSpy = vi.spyOn(apiClient, 'upsertOverallMark').mockResolvedValue({
      id: 'm1',
      user_id: 'u1',
      record_date: '2026-12-01',
      scope_type: 'overall',
      tracker_id: null,
      preset_id: 'p-green',
      status_key: 'green',
      status_kind: 'complete',
      status_label_snapshot: 'On Track',
      color_token_snapshot: '#10b981',
      notes: 'Solid day',
      created_at_utc: '',
      updated_at_utc: '',
      version: 1,
    });

    render(
      <MemoryRouter>
        <CalendarPage />
      </MemoryRouter>,
    );

    const dayBtn = await screen.findByRole('button', { name: '2026-12-01: Unlogged' });
    await user.click(dayBtn);
    await user.type(await screen.findByLabelText('Notes (optional)'), 'Solid day');
    await user.click(screen.getByRole('button', { name: 'Save Mark' }));

    await waitFor(() => {
      expect(upsertSpy).toHaveBeenCalledWith('2026-12-01', {
        preset_id: 'p-green',
        notes: 'Solid day',
      });
    });
  });

  it('switches to Year heatmap view and displays leap year legend and cells', async () => {
    vi.spyOn(apiClient, 'listStatusPresets').mockResolvedValue(PRESETS);
    vi.spyOn(apiClient, 'getOverallHeatmap').mockResolvedValue(HEATMAP_2024);
    vi.spyOn(apiClient, 'getDaySummaries').mockResolvedValue({
      record_date: '2026-12-23',
      flags: null,
      overall_mark: null,
      summaries: [],
    });

    render(
      <MemoryRouter initialEntries={['/calendar?view=year']}>
        <CalendarPage />
      </MemoryRouter>,
    );

    expect(await screen.findByText('Leap Year')).toBeInTheDocument();
    expect(screen.getByLabelText('Heatmap legend')).toBeInTheDocument();
    expect(
      screen.getByRole('gridcell', { name: /2024-02-29.*On Track.*2 entries/i }),
    ).toBeInTheDocument();
  });

  it('switches to Week matrix view and renders Monday-Sunday tracker rows', async () => {
    vi.spyOn(apiClient, 'listStatusPresets').mockResolvedValue(PRESETS);
    vi.spyOn(apiClient, 'getWeekMatrix').mockResolvedValue(WEEK_DATA);

    render(
      <MemoryRouter initialEntries={['/calendar?view=week']}>
        <CalendarPage />
      </MemoryRouter>,
    );

    expect((await screen.findAllByText('Deep Study')).length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText('1/7').length).toBeGreaterThanOrEqual(1);
    expect(screen.getByRole('button', { name: 'Today' })).toBeInTheDocument();
  });
});
