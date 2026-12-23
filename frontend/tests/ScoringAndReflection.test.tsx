import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router';
import { ScoreRing } from '../src/components/ScoreRing';
import { DailyInspectorPage } from '../src/features/calendar/DailyInspectorPage';
import { ScoringPage } from '../src/features/scoring/ScoringPage';
import { TrackerScoringConfigEditor } from '../src/features/scoring/TrackerScoringConfigEditor';
import { apiClient } from '../src/lib/apiClient';
import type {
  DailyScoreRead,
  FormulaVersionRead,
  ReflectionRead,
  TrackerRead,
} from '../src/lib/platformTypes';

const MOCK_SCORE: DailyScoreRead = {
  id: 'ds-1',
  persisted: true,
  record_date: '2026-12-23',
  formula_version: 'v2.0.0',
  total_score: '92.86',
  coverage_pct: '87.50',
  min_coverage_pct_snapshot: '50.00',
  active_trackers_count: 2,
  scheduled_scored_count: 3,
  partial_count: 0,
  opted_in_trackers_count: 3,
  is_valid_day: true,
  output_quality_index: '90.00',
  consistency_index_14d: '85.00',
  missing_policy_used: 'normalize_active',
  config_snapshot_json: {},
  workspace_summaries: [
    {
      group_id: 'ws-1',
      group_name: 'Discipline',
      score: '92.86',
      coverage_pct: '87.50',
      active_count: 2,
      scheduled_count: 3,
      is_valid: true,
    },
  ],
  category_summaries: [],
  tracker_snapshots: [
    {
      id: 'snap-1',
      tracker_id: 't-1',
      tracker_name_snapshot: 'Deep Study',
      weight_snapshot: '20.00',
      rule_type_snapshot: 'threshold_linear',
      score: '8.75',
      data_status: 'logged',
      inputs_snapshot_json: { explanation: '210 min / 240 min -> 8.75/10' },
    },
  ],
  is_current: true,
  computed_at_utc: '2026-12-23T10:00:00Z',
};

const MOCK_FORMULAS: FormulaVersionRead[] = [
  {
    version: 'v1.0.0',
    name: 'Baseline Objective Rubric v1',
    description: 'Preserved baseline.',
    rubric_definition_json: {},
    is_system: true,
    is_active: false,
    is_deprecated: false,
    released_at_utc: '2026-12-21T00:00:00Z',
  },
  {
    version: 'v2.0.0',
    name: 'Configurable Platform Scoring v2',
    description: 'Active v2 configurable scoring.',
    rubric_definition_json: {},
    is_system: true,
    is_active: true,
    is_deprecated: false,
    released_at_utc: '2026-12-23T00:00:00Z',
  },
];

const MOCK_REFLECTION: ReflectionRead = {
  id: 'ref-1',
  user_id: 'u-1',
  period_type: 'daily',
  period_key: '2026-12-23',
  mood_rating: 4,
  energy_rating: 5,
  wins_text: 'Completed scoring verification.',
  friction_text: null,
  next_focus_text: null,
  missed_targets_json: null,
  freeform_markdown: 'Felt focused.',
  honesty_check_completed: true,
  created_at_utc: '2026-12-23T11:00:00Z',
  updated_at_utc: '2026-12-23T11:00:00Z',
  version: 1,
};

afterEach(() => {
  vi.restoreAllMocks();
});

describe('ScoreRing v2 states', () => {
  it('distinguishes genuine 0.0 from insufficient data and unconfigured states', () => {
    const { rerender } = render(
      <ScoreRing
        score={0}
        loggedCount={2}
        totalCategories={2}
        coveragePct={100}
        minCoveragePct={50}
        isValidDay={true}
        hasScoredTrackers={true}
      />,
    );
    expect(screen.getByText('0.0')).toBeInTheDocument();
    expect(screen.getByText('Drift')).toBeInTheDocument();

    rerender(
      <ScoreRing
        score={null}
        loggedCount={1}
        totalCategories={4}
        coveragePct={25}
        minCoveragePct={50}
        isValidDay={false}
        hasScoredTrackers={true}
      />,
    );
    expect(screen.getByText('—')).toBeInTheDocument();
    expect(screen.getByText('Insufficient Data')).toBeInTheDocument();

    rerender(<ScoreRing score={null} loggedCount={0} hasScoredTrackers={false} />);
    expect(screen.getByText('Not Configured')).toBeInTheDocument();
  });
});

describe('ScoringPage & DailyReflection', () => {
  it('renders breakdown, formula version history, custom version creation, and recalculation', async () => {
    const user = userEvent.setup();
    vi.spyOn(apiClient, 'getDailyScore').mockResolvedValue(MOCK_SCORE);
    vi.spyOn(apiClient, 'listFormulaVersions').mockResolvedValue(MOCK_FORMULAS);
    const createSpy = vi.spyOn(apiClient, 'createFormulaVersion').mockResolvedValue({
      ...MOCK_FORMULAS[1]!,
      version: 'v2.1.0',
      name: 'Strict v2.1',
      is_system: false,
      is_active: false,
    });
    const recalcSpy = vi.spyOn(apiClient, 'recalculateScores').mockResolvedValue({
      from_date: '2026-12-23',
      to_date: '2026-12-23',
      formula_version: 'v2.0.0',
      recalculated_dates: 1,
      superseded_count: 1,
      created_count: 1,
      scores: [MOCK_SCORE],
    });

    render(
      <MemoryRouter initialEntries={['/scoring']}>
        <ScoringPage />
      </MemoryRouter>,
    );

    expect(await screen.findByText('Deep Study')).toBeInTheDocument();
    expect(screen.getByText(/92\.86/)).toBeInTheDocument();
    expect(screen.getByText('92.9')).toBeInTheDocument();
    expect(screen.getByText('Discipline')).toBeInTheDocument();

    await user.click(screen.getByRole('tab', { name: 'Formulas & Recalculation' }));
    expect(await screen.findByText('Baseline Objective Rubric v1')).toBeInTheDocument();
    expect(screen.getByText('Configurable Platform Scoring v2')).toBeInTheDocument();

    await user.type(screen.getByLabelText('Name'), 'Strict v2.1');
    await user.type(screen.getByLabelText('Description'), 'Higher coverage requirement.');
    await user.click(screen.getByRole('button', { name: 'Create Version' }));
    await waitFor(() => {
      expect(createSpy).toHaveBeenCalledTimes(1);
    });

    await user.click(screen.getByRole('button', { name: 'Recalculate Range' }));
    await waitFor(() => {
      expect(recalcSpy).toHaveBeenCalledTimes(1);
    });
  });

  it('saves daily reflection independently on DailyInspectorPage and opens history', async () => {
    const user = userEvent.setup();
    vi.spyOn(apiClient, 'getDaySummaries').mockResolvedValue({
      record_date: '2026-12-23',
      flags: null,
      overall_mark: null,
      summaries: [],
    });
    vi.spyOn(apiClient, 'listStatusPresets').mockResolvedValue([]);
    vi.spyOn(apiClient, 'getDailyScore').mockResolvedValue(MOCK_SCORE);
    vi.spyOn(apiClient, 'getReflection').mockResolvedValue({
      exists: false,
      period_type: 'daily',
      period_key: '2026-12-23',
      reflection: null,
    });
    const upsertSpy = vi.spyOn(apiClient, 'upsertReflection').mockResolvedValue(MOCK_REFLECTION);
    vi.spyOn(apiClient, 'listReflections').mockResolvedValue([MOCK_REFLECTION]);

    render(
      <MemoryRouter initialEntries={['/daily/2026-12-23']}>
        <Routes>
          <Route path="/daily/:date" element={<DailyInspectorPage />} />
        </Routes>
      </MemoryRouter>,
    );

    expect(await screen.findByText('Daily Score Breakdown ·')).toBeInTheDocument();
    await user.click(await screen.findByRole('button', { name: 'Mood 4' }));
    await user.type(screen.getByLabelText('Wins'), 'Completed scoring verification.');
    await user.click(screen.getByRole('button', { name: 'Save Reflection' }));

    await waitFor(() => {
      expect(upsertSpy).toHaveBeenCalledTimes(1);
    });
    expect(upsertSpy.mock.calls[0]?.[2].mood_rating).toBe(4);
    expect(await screen.findByText('Saved')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'View Reflection History' }));
    expect(await screen.findByText(/Completed scoring verification/i)).toBeInTheDocument();
  });

  it('allows free-form editing in range_tiers JSON editor and reports invalid JSON', async () => {
    const user = userEvent.setup();
    const tracker: TrackerRead = {
      id: 'trk-rt',
      user_id: 'u-1',
      workspace_id: null,
      category_id: null,
      template_key: null,
      name: 'Screen Time',
      description: null,
      icon: 'clock',
      color_token: 'indigo',
      entry_mode: 'single_daily',
      tracking_mode: 'manual_input',
      target_config_json: null,
      schedule_json: { type: 'daily' },
      status_config_json: {},
      show_in_calendar: true,
      visibility: 'standard',
      rating_enabled: false,
      rating_config_json: null,
      scoring_enabled: true,
      scoring_weight: '10.00',
      scoring_rule_type: 'range_tiers',
      scoring_config_json: {
        field_key: 'minutes',
        scale_min: '0',
        scale_max: '10',
        tiers: [
          {
            min: '0',
            min_inclusive: true,
            max: null,
            max_inclusive: true,
            rating: '10',
            label: 'Optimal',
          },
        ],
      },
      connector_key: null,
      sort_order: 0,
      is_archived: false,
      archived_at_utc: null,
      entry_count: 0,
      created_at_utc: '2026-12-23T00:00:00Z',
      updated_at_utc: '2026-12-23T00:00:00Z',
      version: 1,
      fields: [
        {
          id: 'f-1',
          user_id: 'u-1',
          tracker_id: 'trk-rt',
          field_key: 'minutes',
          label: 'Minutes',
          field_type: 'duration',
          unit: 'min',
          is_required: true,
          is_primary_metric: true,
          aggregation_mode: 'sum',
          default_value_json: null,
          validation_json: {},
          sort_order: 0,
          is_archived: false,
          created_at_utc: '2026-12-23T00:00:00Z',
          updated_at_utc: '2026-12-23T00:00:00Z',
          version: 1,
        },
      ],
    };
    const validateSpy = vi.spyOn(apiClient, 'validateScoringRule');

    render(<TrackerScoringConfigEditor tracker={tracker} onSaved={() => {}} />);

    const textarea = screen.getByLabelText('Range tiers JSON') as HTMLTextAreaElement;
    await user.clear(textarea);
    await user.type(textarea, '{{invalid');
    expect(textarea.value).toBe('{invalid');

    await user.click(screen.getByRole('button', { name: 'Validate & Preview' }));
    expect(
      await screen.findByText('Range tiers configuration must be valid JSON.'),
    ).toBeInTheDocument();
    expect(validateSpy).not.toHaveBeenCalled();
  });
});
