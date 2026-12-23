import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { AddTrackerModal } from '../src/features/trackers/AddTrackerModal';
import { apiClient } from '../src/lib/apiClient';
import type { TrackerRead } from '../src/lib/platformTypes';

const CREATED_TRACKER: TrackerRead = {
  id: 'trk-1',
  user_id: 'u1',
  workspace_id: null,
  category_id: null,
  template_key: null,
  name: 'Daily Walk',
  description: null,
  icon: 'activity',
  color_token: 'indigo',
  entry_mode: 'single_daily',
  tracking_mode: 'yes_no',
  target_config_json: null,
  schedule_json: { type: 'daily' },
  status_config_json: {},
  show_in_calendar: true,
  visibility: 'standard',
  rating_enabled: false,
  rating_config_json: null,
  scoring_enabled: false,
  scoring_weight: '10.00',
  scoring_rule_type: null,
  scoring_config_json: null,
  connector_key: null,
  sort_order: 0,
  is_archived: false,
  archived_at_utc: null,
  entry_count: 0,
  created_at_utc: '2026-12-21T00:00:00Z',
  updated_at_utc: '2026-12-21T00:00:00Z',
  version: 1,
  fields: [],
};

afterEach(() => {
  vi.restoreAllMocks();
});

describe('AddTrackerModal', () => {
  it('walks through the 5-step wizard and creates a standalone yes_no tracker', async () => {
    const user = userEvent.setup();
    const createSpy = vi.spyOn(apiClient, 'createTracker').mockResolvedValue(CREATED_TRACKER);
    const onCreated = vi.fn();

    render(<AddTrackerModal isOpen={true} onClose={vi.fn()} onCreated={onCreated} />);

    await user.type(screen.getByLabelText('Tracker name'), 'Daily Walk');
    await user.selectOptions(screen.getByLabelText('Tracking Mode'), 'yes_no');
    await user.click(screen.getByRole('button', { name: 'Next' }));
    await user.click(screen.getByRole('button', { name: 'Next' }));
    await user.click(screen.getByRole('button', { name: 'Next' }));
    await user.click(screen.getByRole('button', { name: 'Next' }));
    await user.click(screen.getByRole('button', { name: 'Create Tracker' }));

    await waitFor(() => {
      expect(createSpy).toHaveBeenCalledTimes(1);
    });
    expect(createSpy.mock.calls[0]?.[0].workspace_id).toBeNull();
    expect(createSpy.mock.calls[0]?.[0].tracking_mode).toBe('yes_no');
    expect(onCreated).toHaveBeenCalledWith(CREATED_TRACKER);
  });
});
