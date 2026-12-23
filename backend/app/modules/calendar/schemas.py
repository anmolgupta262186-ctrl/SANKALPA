"""Pydantic schemas for calendar presets, marks, summaries, and rebuild (ARD-10, 14, 15)."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_serializer, field_validator

from app.modules.workspaces.constants import is_valid_color_token

PresetStatusKind = Literal["complete", "partial", "missed", "neutral"]
SummaryStatusKind = Literal["complete", "partial", "missed", "neutral", "unlogged"]
MarkScopeType = Literal["overall", "tracker"]


class StatusPresetCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status_key: str = Field(
        ..., min_length=1, max_length=40, pattern=r"^[a-z0-9][a-z0-9_\-]{0,39}$"
    )
    label: str = Field(..., min_length=1, max_length=60)
    status_kind: PresetStatusKind
    color_token: str
    sort_order: int = Field(default=0, ge=0, le=1000)

    @field_validator("label")
    @classmethod
    def check_label(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("label must not be blank")
        return cleaned

    @field_validator("color_token")
    @classmethod
    def check_color(cls, value: str) -> str:
        if not is_valid_color_token(value):
            raise ValueError("color_token must be an allowed token name or #RRGGBB hex")
        return value


class StatusPresetUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int = Field(..., ge=1)
    label: str | None = Field(default=None, min_length=1, max_length=60)
    status_kind: PresetStatusKind | None = None
    color_token: str | None = None
    sort_order: int | None = Field(default=None, ge=0, le=1000)

    @field_validator("label")
    @classmethod
    def check_label(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("label must not be blank")
        return cleaned

    @field_validator("color_token")
    @classmethod
    def check_color(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if not is_valid_color_token(value):
            raise ValueError("color_token must be an allowed token name or #RRGGBB hex")
        return value


class StatusPresetRead(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    status_key: str
    label: str
    status_kind: PresetStatusKind
    color_token: str
    sort_order: int
    is_default: bool
    is_archived: bool
    created_at_utc: datetime
    updated_at_utc: datetime
    version: int


class DayMarkUpsert(BaseModel):
    model_config = ConfigDict(extra="forbid")

    preset_id: uuid.UUID | None = None
    status_key: str | None = Field(default=None, min_length=1, max_length=40)
    status_kind: PresetStatusKind | None = None
    status_label: str | None = Field(default=None, min_length=1, max_length=60)
    color_token: str | None = None
    notes: str | None = Field(default=None, max_length=4000)
    version: int | None = Field(default=None, ge=1)

    @field_validator("color_token")
    @classmethod
    def check_color(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if not is_valid_color_token(value):
            raise ValueError("color_token must be an allowed token name or #RRGGBB hex")
        return value


class DayMarkRead(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    record_date: date
    scope_type: MarkScopeType
    tracker_id: uuid.UUID | None
    preset_id: uuid.UUID | None
    status_key: str
    status_kind: PresetStatusKind
    status_label_snapshot: str
    color_token_snapshot: str
    notes: str | None
    created_at_utc: datetime
    updated_at_utc: datetime
    version: int


class DayEntrySnippet(BaseModel):
    id: uuid.UUID
    tracker_id: uuid.UUID
    record_date: date
    occurred_at_utc: datetime
    values_json: dict[str, Any]
    primary_numeric_value: Decimal | None
    primary_boolean_value: bool | None
    computed_status_key: str
    status_override_key: str | None
    notes: str | None
    source: str
    version: int

    @field_serializer("primary_numeric_value")
    def serialize_decimal(self, value: Decimal | None) -> str | None:
        if value is None:
            return None
        return f"{value:f}"


class DailySummaryRead(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    tracker_id: uuid.UUID
    tracker_name: str | None = None
    tracker_icon: str | None = None
    tracker_color_token: str | None = None
    tracking_mode: str | None = None
    record_date: date
    is_scheduled: bool
    is_exempt: bool
    entry_count: int
    aggregated_value: Decimal | None
    field_aggregates_json: dict[str, Any]
    target_value: Decimal | None
    completion_ratio: Decimal | None
    status_key: str
    status_label_snapshot: str
    status_kind: SummaryStatusKind
    status_source: str
    status_color_token: str
    computed_rating: Decimal | None
    rating_scale_max: Decimal | None
    rating_explanation_json: dict[str, Any] | None
    updated_at_utc: datetime
    entries: list[DayEntrySnippet] = Field(default_factory=list)

    @field_serializer(
        "aggregated_value",
        "target_value",
        "completion_ratio",
        "computed_rating",
        "rating_scale_max",
    )
    def serialize_decimal(self, value: Decimal | None) -> str | None:
        if value is None:
            return None
        return f"{value:f}"


class DayFlagsUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_rest_day: bool = False
    is_sick_or_travel_day: bool = False
    zero_spend_confirmed: bool = False


class DayFlagsRead(BaseModel):
    record_date: date
    day_timezone: str
    is_rest_day: bool
    is_sick_or_travel_day: bool
    zero_spend_confirmed: bool
    version: int


class CalendarMonthDay(BaseModel):
    record_date: date
    status_key: str
    status_label: str
    status_kind: SummaryStatusKind
    status_source: str
    status_color_token: str
    entry_count: int = 0
    aggregated_value: str | None = None
    logged_tracker_count: int = 0
    scheduled_tracker_count: int = 0
    has_manual_mark: bool = False
    has_notes: bool = False
    is_rest_day: bool = False
    is_sick_or_travel_day: bool = False
    zero_spend_confirmed: bool = False
    manual_mark: DayMarkRead | None = None
    computed_rating: str | None = None
    rating_scale_max: str | None = None


class CalendarMonthRead(BaseModel):
    year: int
    month: int
    scope: str  # 'overall' | 'tracker'
    tracker_id: uuid.UUID | None = None
    today: date | None = None
    timezone: str | None = None
    week_start_day: int = 1
    days: list[CalendarMonthDay]


class CalendarHeatmapDay(BaseModel):
    record_date: date
    status_key: str
    status_label: str
    status_kind: SummaryStatusKind
    status_source: str
    status_color_token: str
    intensity: int = Field(default=0, ge=0, le=4)
    entry_count: int = 0
    logged_tracker_count: int = 0
    scheduled_tracker_count: int = 0
    has_manual_mark: bool = False
    has_notes: bool = False
    is_rest_day: bool = False
    is_sick_or_travel_day: bool = False
    computed_rating: str | None = None
    rating_scale_max: str | None = None


class HeatmapStats(BaseModel):
    active_days: int = 0
    complete_days: int = 0
    partial_days: int = 0
    missed_days: int = 0
    exempt_days: int = 0
    manual_mark_days: int = 0
    unlogged_days: int = 0
    total_entries: int = 0


class CalendarHeatmapRead(BaseModel):
    year: int
    is_leap_year: bool
    total_days: int
    week_start_day: int = 1
    timezone: str
    today: date
    scope: Literal["overall", "tracker"]
    tracker_id: uuid.UUID | None = None
    tracker_name: str | None = None
    available_years: list[int]
    stats: HeatmapStats
    days: list[CalendarHeatmapDay]


class CalendarWeekDayHeader(BaseModel):
    record_date: date
    day_of_week: int  # 0=Mon..6=Sun
    is_today: bool
    is_rest_day: bool = False
    is_sick_or_travel_day: bool = False
    overall_mark: DayMarkRead | None = None


class CalendarWeekCell(BaseModel):
    record_date: date
    is_scheduled: bool
    is_exempt: bool = False
    entry_count: int = 0
    aggregated_value: str | None = None
    status_key: str
    status_label: str
    status_kind: SummaryStatusKind
    status_source: str
    status_color_token: str
    has_manual_mark: bool = False
    has_notes: bool = False
    computed_rating: str | None = None
    rating_scale_max: str | None = None


class CalendarWeekTrackerRow(BaseModel):
    tracker_id: uuid.UUID
    tracker_name: str
    tracker_icon: str
    tracker_color_token: str
    tracking_mode: str
    entry_mode: str
    workspace_id: uuid.UUID | None = None
    workspace_name: str | None = None
    is_archived: bool = False
    cells: list[CalendarWeekCell]
    week_logged_days: int = 0
    week_complete_days: int = 0
    week_total_entries: int = 0


class CalendarWeekRead(BaseModel):
    start_date: date
    end_date: date
    today: date
    timezone: str
    days: list[CalendarWeekDayHeader]
    rows: list[CalendarWeekTrackerRow]


class DayInspectorSummariesRead(BaseModel):
    record_date: date
    flags: DayFlagsRead | None = None
    overall_mark: DayMarkRead | None = None
    summaries: list[DailySummaryRead]


class RebuildRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    from_date: date
    to_date: date
    tracker_id: uuid.UUID | None = None


class RebuildResponse(BaseModel):
    from_date: date
    to_date: date
    tracker_count: int
    rebuilt_rows: int
