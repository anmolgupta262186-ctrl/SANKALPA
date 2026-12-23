import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import { CommandPalette } from '../src/components/CommandPalette';
import { PlatformProvider } from '../src/app/providers/PlatformProvider';
import { TrackerAggregationSummary } from '../src/features/trackers/TrackerAggregationSummary';
import { CategoryManagerModal } from '../src/features/workspaces/CategoryManagerModal';
import { apiClient, type SettingsRead } from '../src/lib/apiClient';
import { formatRateAsPercent } from '../src/lib/format';
import type {
  CategoryRead,
  TrackerAggregationsResponse,
  TrackerRead,
} from '../src/lib/platformTypes';

afterEach(() => {
  vi.restoreAllMocks();
});

describe('M2 UX Polish & M3 CommandPalette', () => {
  it('formats Achievement Rate as exact percentages', () => {
    expect(formatRateAsPercent('0.5000')).toBe('50.0%');
    expect(formatRateAsPercent('1.0000')).toBe('100.0%');
    expect(formatRateAsPercent('0.3333')).toBe('33.3%');
    expect(formatRateAsPercent('0.0000')).toBe('0.0%');
    expect(formatRateAsPercent('0.6667')).toBe('66.7%');
    expect(formatRateAsPercent(null)).toBe('—');
  });

  it('renders Achievement Rate as percentage in TrackerAggregationSummary', async () => {
    const tracker: TrackerRead = {
      id: 't-yn',
      user_id: 'u1',
      workspace_id: null,
      category_id: null,
      template_key: null,
      name: 'Meditation',
      description: null,
      icon: 'sun',
      color_token: 'emerald',
      entry_mode: 'multi_entry',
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
      entry_count: 2,
      created_at_utc: '',
      updated_at_utc: '',
      version: 1,
      fields: [],
    };
    const agg: TrackerAggregationsResponse = {
      tracker_id: 't-yn',
      tracking_mode: 'yes_no',
      period: 'daily',
      from_date: '2026-12-20',
      to_date: '2026-12-21',
      week_start_day: 1,
      totals: {
        has_entries: true,
        entry_count: 2,
        fields: {},
        yes_no_summary: {
          count: 2,
          achieved_count: 1,
          not_achieved_count: 1,
          achievement_rate: '0.5000',
        },
      },
      buckets: [],
      group_by_field_key: null,
      is_disjoint_partition: true,
      overlap_notice: null,
      groups: null,
    };
    vi.spyOn(apiClient, 'getTrackerAggregations').mockResolvedValue(agg);

    render(<TrackerAggregationSummary tracker={tracker} />);
    expect(await screen.findByText('50.0%')).toBeInTheDocument();
    expect(screen.queryByText('0.5000')).not.toBeInTheDocument();
  });

  it('supports inline category rename in CategoryManagerModal', async () => {
    const user = userEvent.setup();
    const cat: CategoryRead = {
      id: 'cat-1',
      user_id: 'u1',
      workspace_id: 'ws-1',
      parent_category_id: null,
      name: 'Algorithms',
      icon: 'tag',
      color_token: 'slate',
      sort_order: 0,
      is_archived: false,
      created_at_utc: '',
      updated_at_utc: '',
      version: 2,
    };
    const updSpy = vi
      .spyOn(apiClient, 'updateCategory')
      .mockResolvedValue({ ...cat, name: 'DSA & Graphs', version: 3 });
    const onChanged = vi.fn();

    render(
      <CategoryManagerModal
        isOpen={true}
        workspaceId="ws-1"
        categories={[cat]}
        onClose={() => {}}
        onChanged={onChanged}
      />,
    );

    await user.click(screen.getByRole('button', { name: 'Rename Algorithms' }));
    const editInput = screen.getByLabelText('Edit Algorithms');
    await user.clear(editInput);
    await user.type(editInput, 'DSA & Graphs');
    await user.click(screen.getByRole('button', { name: 'Save Algorithms' }));

    await waitFor(() => {
      expect(updSpy).toHaveBeenCalledWith('cat-1', {
        version: 2,
        name: 'DSA & Graphs',
        color_token: 'slate',
      });
    });
    expect(onChanged).toHaveBeenCalledTimes(1);
  });

  it('indexes standard trackers and YYYY-MM-DD jumps in CommandPalette while excluding private trackers', async () => {
    const user = userEvent.setup();
    vi.spyOn(apiClient, 'listWorkspaces').mockResolvedValue([]);
    vi.spyOn(apiClient, 'listTrackers').mockResolvedValue([
      {
        id: 'std-1',
        user_id: 'u1',
        workspace_id: null,
        category_id: null,
        template_key: null,
        name: 'Public Reading',
        description: null,
        icon: 'book-open',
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
        created_at_utc: '',
        updated_at_utc: '',
        version: 1,
        fields: [],
      },
      {
        id: 'priv-1',
        user_id: 'u1',
        workspace_id: null,
        category_id: null,
        template_key: null,
        name: 'Hidden Private Tracker',
        description: null,
        icon: 'lock',
        color_token: 'slate',
        entry_mode: 'single_daily',
        tracking_mode: 'yes_no',
        target_config_json: null,
        schedule_json: { type: 'daily' },
        status_config_json: {},
        show_in_calendar: true,
        visibility: 'private',
        rating_enabled: false,
        rating_config_json: null,
        scoring_enabled: false,
        scoring_weight: '10.00',
        scoring_rule_type: null,
        scoring_config_json: null,
        connector_key: null,
        sort_order: 1,
        is_archived: false,
        archived_at_utc: null,
        entry_count: 0,
        created_at_utc: '',
        updated_at_utc: '',
        version: 1,
        fields: [],
      },
    ]);
    vi.spyOn(apiClient, 'getSettings').mockResolvedValue({
      timezone: 'Asia/Kolkata',
      week_start_day: 1,
      hide_private_mode: false,
    } as SettingsRead);

    render(
      <MemoryRouter>
        <PlatformProvider
          refreshToken={0}
          onOpenAddTracker={() => {}}
          onOpenCreateWorkspace={() => {}}
        >
          <CommandPalette isOpen={true} onClose={() => {}} />
        </PlatformProvider>
      </MemoryRouter>,
    );

    expect(await screen.findByText('Public Reading')).toBeInTheDocument();
    expect(screen.queryByText('Hidden Private Tracker')).not.toBeInTheDocument();

    const searchInput = screen.getByLabelText('Search routes');
    await user.type(searchInput, '2026-12-15');
    expect(await screen.findByText('Jump to 2026-12-15')).toBeInTheDocument();
  });
});
