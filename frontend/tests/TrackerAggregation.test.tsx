import { render, screen } from '@testing-library/react';
import { TrackerAggregationSummary } from '../src/features/trackers/TrackerAggregationSummary';
import { apiClient } from '../src/lib/apiClient';
import type { TrackerAggregationsResponse, TrackerRead } from '../src/lib/platformTypes';

const MOCK_TRACKER: TrackerRead = {
  id: 't1',
  user_id: 'u1',
  workspace_id: null,
  category_id: null,
  template_key: null,
  name: 'Expenses',
  description: null,
  icon: 'wallet',
  color_token: 'emerald',
  entry_mode: 'multi_entry',
  tracking_mode: 'manual_input',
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
  fields: [
    {
      id: 'f1',
      user_id: 'u1',
      tracker_id: 't1',
      field_key: 'amount',
      label: 'Amount',
      field_type: 'currency',
      unit: 'INR',
      is_required: true,
      is_primary_metric: true,
      aggregation_mode: 'sum',
      validation_json: { currency_code: 'INR', decimals: 2 },
      sort_order: 0,
      is_archived: false,
      created_at_utc: '',
      updated_at_utc: '',
      version: 1,
    },
    {
      id: 'f2',
      user_id: 'u1',
      tracker_id: 't1',
      field_key: 'tags',
      label: 'Tags',
      field_type: 'multi_select',
      unit: null,
      is_required: false,
      is_primary_metric: false,
      aggregation_mode: 'count',
      validation_json: { options: [{ key: 'work', label: 'Work' }] },
      sort_order: 1,
      is_archived: false,
      created_at_utc: '',
      updated_at_utc: '',
      version: 1,
    },
  ],
};

const MOCK_AGG: TrackerAggregationsResponse = {
  tracker_id: 't1',
  tracking_mode: 'manual_input',
  period: 'daily',
  from_date: '2026-12-21',
  to_date: '2026-12-22',
  week_start_day: 1,
  totals: {
    has_entries: true,
    entry_count: 2,
    fields: {
      amount: {
        field_key: 'amount',
        field_type: 'currency',
        mode: 'sum',
        unit_snapshot: 'INR',
        has_entries: true,
        count: 2,
        value: '0.30',
        sum: '0.30',
        avg: '0.15',
        min: '0.00',
        max: '0.30',
        latest: '0.00',
      },
    },
  },
  buckets: [
    {
      period_key: '2026-12-21',
      start_date: '2026-12-21',
      end_date: '2026-12-21',
      has_entries: true,
      entry_count: 1,
      fields: {
        amount: {
          field_key: 'amount',
          field_type: 'currency',
          mode: 'sum',
          unit_snapshot: 'INR',
          has_entries: true,
          count: 1,
          value: '0.00',
          sum: '0.00',
          avg: '0.00',
          min: '0.00',
          max: '0.00',
          latest: '0.00',
        },
      },
    },
    {
      period_key: '2026-12-22',
      start_date: '2026-12-22',
      end_date: '2026-12-22',
      has_entries: false,
      entry_count: 0,
      fields: {},
    },
  ],
  group_by_field_key: 'tags',
  is_disjoint_partition: false,
  overlap_notice: 'Group totals may overlap and must not be added together.',
  groups: [
    {
      group_key: 'work',
      label: 'Work',
      share_pct: null,
      has_entries: true,
      entry_count: 1,
      fields: {},
    },
  ],
};

afterEach(() => {
  vi.restoreAllMocks();
});

describe('TrackerAggregationSummary', () => {
  it('renders overlap warning for multi_select groups and distinguishes explicit 0.00 from empty buckets', async () => {
    vi.spyOn(apiClient, 'getTrackerAggregations').mockResolvedValue(MOCK_AGG);

    render(<TrackerAggregationSummary tracker={MOCK_TRACKER} />);

    expect(await screen.findByText('0.30 INR')).toBeInTheDocument();
    expect(screen.getByText(/must not be added together/i)).toBeInTheDocument();
    expect(screen.getByText(/0\.00 INR/)).toBeInTheDocument();
    expect(screen.getByText('No entries')).toBeInTheDocument();
  });
});
