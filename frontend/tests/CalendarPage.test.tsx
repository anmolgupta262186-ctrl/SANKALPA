import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import { CalendarPage } from '../src/features/calendar/CalendarPage';
import { apiClient } from '../src/lib/apiClient';
import type { CalendarMonthRead, StatusPresetRead } from '../src/lib/platformTypes';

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
  days: [
    {
      record_date: '2026-12-01',
      status_key: 'unlogged',
      status_label: 'Unlogged',
      status_kind: 'unlogged',
      status_source: 'unlogged',
      status_color_token: '#1F2631',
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

afterEach(() => {
  vi.restoreAllMocks();
});

describe('CalendarPage', () => {
  it('supports marking an unlogged date with zero trackers', async () => {
    const user = userEvent.setup();
    vi.spyOn(apiClient, 'getOverallMonth').mockResolvedValue(MONTH_DATA);
    vi.spyOn(apiClient, 'listStatusPresets').mockResolvedValue(PRESETS);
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
});
