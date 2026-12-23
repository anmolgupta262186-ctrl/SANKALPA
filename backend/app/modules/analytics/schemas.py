"""Pydantic response schemas for read-only Analytics & Correlation APIs (M5)."""

import uuid
from datetime import date
from typing import Literal

from pydantic import BaseModel

GranularityType = Literal["daily", "weekly", "monthly", "yearly"]
CorrelationStatusType = Literal["computed", "insufficient_data", "zero_variance"]
CorrelationStrengthType = Literal[
    "strong", "moderate", "weak", "negligible", "none", "insufficient"
]
CorrelationDirectionType = Literal["positive", "negative", "none"]
ComparisonDirectionType = Literal["up", "down", "flat", "unavailable"]


class DayStateDistribution(BaseModel):
    total_days: int
    logged_days: int
    complete_days: int
    partial_days: int
    missed_days: int
    exempt_days: int
    unlogged_days: int
    not_scheduled_days: int
    valid_score_days: int
    insufficient_coverage_days: int


class WeekdayConsistencyItem(BaseModel):
    weekday: int
    label: str
    scheduled_days: int
    logged_days: int
    complete_days: int
    exempt_days: int
    coverage_pct: str | None
    completion_rate_pct: str | None
    avg_score: str | None


class AnalyticsScorePoint(BaseModel):
    record_date: date
    total_score: str | None
    coverage_pct: str | None
    is_valid_day: bool
    is_exempt: bool
    logged_count: int
    scheduled_count: int
    formula_version: str | None = None


class AnalyticsReflectionSummary(BaseModel):
    daily_count: int
    weekly_count: int
    monthly_count: int
    honesty_checks_completed: int
    avg_mood: str | None
    avg_energy: str | None


class AnalyticsOverviewRead(BaseModel):
    from_date: date
    to_date: date
    timezone: str
    week_start_day: int
    include_archived: bool
    standard_tracker_count: int
    avg_score: str | None
    score_stddev: str | None
    best_score: str | None
    best_score_date: date | None
    coverage_pct: str | None
    completion_rate_pct: str | None
    consistency_index_14d: str | None
    avg_output_quality_index: str | None
    current_streak_days: int
    longest_streak_days: int
    total_entries: int
    day_states: DayStateDistribution
    weekday_consistency: list[WeekdayConsistencyItem]
    reflections: AnalyticsReflectionSummary
    daily_scores: list[AnalyticsScorePoint]


class TrendBucketPoint(BaseModel):
    bucket_key: str
    start_date: date
    end_date: date
    total_days: int
    scheduled_days: int
    logged_days: int
    complete_days: int
    partial_days: int
    missed_days: int
    exempt_days: int
    unlogged_days: int
    not_scheduled_days: int
    valid_score_days: int
    insufficient_coverage_days: int
    entry_count: int
    avg_score: str | None
    coverage_pct: str | None
    completion_rate_pct: str | None
    metric_value: str | None = None
    metric_unit: str | None = None
    metric_aggregation_mode: str | None = None
    has_data: bool = False
    is_explicit_zero: bool = False
    avg_rating: str | None = None
    formula_version: str | None = None


class AnalyticsTrendsRead(BaseModel):
    from_date: date
    to_date: date
    granularity: GranularityType
    week_start_day: int
    timezone: str
    scope: Literal["overall", "tracker", "workspace", "category"]
    scope_id: uuid.UUID | None = None
    scope_name: str | None = None
    metric_unit: str | None = None
    metric_aggregation_mode: str | None = None
    include_archived: bool
    buckets: list[TrendBucketPoint]


class TrackerPerformanceItem(BaseModel):
    tracker_id: uuid.UUID
    name: str
    icon: str
    color_token: str
    workspace_id: uuid.UUID | None
    workspace_name: str | None
    category_id: uuid.UUID | None
    category_name: str | None
    tracking_mode: str
    entry_mode: str
    is_archived: bool
    scoring_enabled: bool
    primary_field_key: str | None
    primary_field_type: str | None
    primary_unit: str | None
    aggregation_mode: str | None
    scheduled_days: int
    logged_days: int
    complete_days: int
    partial_days: int
    missed_days: int
    exempt_days: int
    unlogged_days: int
    not_scheduled_days: int
    total_entries: int
    coverage_pct: str | None
    completion_rate_pct: str | None
    metric_value: str | None
    is_explicit_zero: bool
    avg_rating: str | None
    avg_score: str | None
    current_streak_days: int
    longest_streak_days: int


class GroupBreakdownItem(BaseModel):
    group_id: uuid.UUID | None
    name: str
    color_token: str
    tracker_count: int
    scheduled_tracker_days: int
    logged_tracker_days: int
    complete_tracker_days: int
    partial_tracker_days: int
    missed_tracker_days: int
    exempt_tracker_days: int
    total_entries: int
    coverage_pct: str | None
    completion_rate_pct: str | None
    avg_score: str | None


class AnalyticsBreakdownRead(BaseModel):
    from_date: date
    to_date: date
    timezone: str
    include_archived: bool
    workspaces: list[GroupBreakdownItem]
    categories: list[GroupBreakdownItem]
    trackers: list[TrackerPerformanceItem]


class PeriodWindowSummary(BaseModel):
    from_date: date
    to_date: date
    total_days: int
    logged_days: int
    complete_days: int
    exempt_days: int
    valid_score_days: int
    total_entries: int
    avg_score: str | None
    coverage_pct: str | None
    completion_rate_pct: str | None
    metric_value: str | None = None
    metric_unit: str | None = None
    avg_rating: str | None = None
    avg_mood: str | None = None
    avg_energy: str | None = None


class ComparisonDeltaItem(BaseModel):
    metric_key: str
    label: str
    unit: str | None = None
    period_a: str | None
    period_b: str | None
    delta: str | None
    pct_change: str | None
    direction: ComparisonDirectionType


class TrackerDeltaItem(BaseModel):
    tracker_id: uuid.UUID
    name: str
    color_token: str
    primary_unit: str | None
    period_a_coverage_pct: str | None
    period_b_coverage_pct: str | None
    coverage_delta: str | None
    period_a_completion_pct: str | None
    period_b_completion_pct: str | None
    completion_delta: str | None
    period_a_metric: str | None
    period_b_metric: str | None
    metric_delta: str | None


class AnalyticsCompareRead(BaseModel):
    scope: Literal["overall", "tracker", "workspace", "category"]
    scope_id: uuid.UUID | None = None
    scope_name: str | None = None
    timezone: str
    period_a: PeriodWindowSummary
    period_b: PeriodWindowSummary
    deltas: list[ComparisonDeltaItem]
    tracker_deltas: list[TrackerDeltaItem]


class CorrelationSeriesOption(BaseModel):
    key: str
    label: str
    kind: Literal["overall", "reflection", "tracker_metric", "tracker_rating"]
    unit: str | None = None
    tracker_id: uuid.UUID | None = None


class CorrelationPoint(BaseModel):
    record_date: date
    x: str
    y: str


class CorrelationEvaluationRead(BaseModel):
    series_x_key: str
    series_x_label: str
    series_x_unit: str | None = None
    series_y_key: str
    series_y_label: str
    series_y_unit: str | None = None
    status: CorrelationStatusType
    sample_size: int
    min_required: int
    date_from: date | None
    date_to: date | None
    pearson_r: str | None
    strength: CorrelationStrengthType
    direction: CorrelationDirectionType
    message: str
    causation_disclaimer: str
    points: list[CorrelationPoint]


class AnalyticsCorrelationsRead(BaseModel):
    from_date: date
    to_date: date
    timezone: str
    min_required_samples: int
    causation_disclaimer: str
    available_series: list[CorrelationSeriesOption]
    selected: CorrelationEvaluationRead | None = None
    discovered: list[CorrelationEvaluationRead]
