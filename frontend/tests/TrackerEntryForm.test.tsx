import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { TrackerEntryForm } from '../src/features/trackers/TrackerEntryForm';
import type { TrackerRead } from '../src/lib/platformTypes';

const MANUAL_TRACKER: TrackerRead = {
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
  entry_count: 0,
  created_at_utc: '2026-12-21T00:00:00Z',
  updated_at_utc: '2026-12-21T00:00:00Z',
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
      field_key: 'duration',
      label: 'Minutes',
      field_type: 'duration',
      unit: 'min',
      is_required: false,
      is_primary_metric: false,
      aggregation_mode: 'sum',
      validation_json: {},
      sort_order: 1,
      is_archived: false,
      created_at_utc: '',
      updated_at_utc: '',
      version: 1,
    },
  ],
};

const YES_NO_THRESHOLD_TRACKER: TrackerRead = {
  ...MANUAL_TRACKER,
  id: 't2',
  name: 'Screen Time',
  tracking_mode: 'yes_no',
  target_config_json: {
    kind: 'threshold_condition',
    operator: 'lt',
    target_value: '60',
    unit: 'min',
    condition_label: 'Screen time under 60 min',
  },
  fields: [],
};

describe('TrackerEntryForm', () => {
  it('submits exact Decimal string for currency field without float drift', async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn();

    render(
      <TrackerEntryForm tracker={MANUAL_TRACKER} defaultDate="2026-12-21" onSubmit={onSubmit} />,
    );
    await user.type(screen.getByLabelText('Amount (INR)'), '125.50');
    await user.type(screen.getByLabelText('Minutes (min)'), '30');
    await user.click(screen.getByRole('button', { name: 'Save entry' }));

    expect(onSubmit).toHaveBeenCalledWith({
      record_date: '2026-12-21',
      values_json: { amount: '125.50', duration: 30 },
      notes: null,
    });
  });

  it('enforces XOR toggle between direct Yes/No and measured observed_value', async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn();

    render(
      <TrackerEntryForm
        tracker={YES_NO_THRESHOLD_TRACKER}
        defaultDate="2026-12-21"
        onSubmit={onSubmit}
      />,
    );
    await user.click(screen.getByRole('button', { name: 'Enter Measured Value' }));
    await user.type(screen.getByLabelText('Measured value (min)'), '45');
    await user.click(screen.getByRole('button', { name: 'Save entry' }));

    expect(onSubmit).toHaveBeenCalledWith({
      record_date: '2026-12-21',
      values_json: { observed_value: '45' },
      notes: null,
    });
  });
});
