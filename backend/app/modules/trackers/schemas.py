"""Pydantic schemas for trackers, fields, entries, rating preview, and aggregations."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_serializer, field_validator

from app.modules.workspaces.constants import is_valid_color_token, is_valid_icon

EntryMode = Literal["single_daily", "multi_entry"]
TrackingMode = Literal["manual_input", "yes_no"]
Visibility = Literal["standard", "private"]
FieldType = Literal[
    "boolean",
    "number",
    "duration",
    "rating",
    "checklist",
    "text",
    "select",
    "multi_select",
    "currency",
    "time_of_day",
]
AggregationMode = Literal["sum", "avg", "latest", "max", "min", "count"]
EntrySource = Literal["manual", "timer", "telemetry", "import"]
ScoringRuleType = Literal[
    "binary",
    "threshold_linear",
    "cap_decay",
    "target_band",
    "scale_linear",
    "checklist_ratio",
    "range_tiers",
    "composite_weighted",
]


class TrackerFieldCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    field_key: str = Field(..., min_length=1, max_length=64)
    label: str = Field(..., min_length=1, max_length=80)
    field_type: FieldType
    unit: str | None = Field(default=None, max_length=20)
    is_required: bool = False
    is_primary_metric: bool = False
    aggregation_mode: AggregationMode = "sum"
    default_value_json: Any = None
    validation_json: dict[str, Any] = Field(default_factory=dict)
    sort_order: int = Field(default=0, ge=0, le=1000)

    @field_validator("label")
    @classmethod
    def check_label(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("label must not be blank")
        return cleaned


class TrackerFieldUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int = Field(..., ge=1)
    field_key: str | None = Field(default=None, min_length=1, max_length=64)
    label: str | None = Field(default=None, min_length=1, max_length=80)
    field_type: FieldType | None = None
    unit: str | None = Field(default=None, max_length=20)
    is_required: bool | None = None
    is_primary_metric: bool | None = None
    aggregation_mode: AggregationMode | None = None
    default_value_json: Any = None
    validation_json: dict[str, Any] | None = None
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


class TrackerFieldRead(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    tracker_id: uuid.UUID
    field_key: str
    label: str
    field_type: FieldType
    unit: str | None
    is_required: bool
    is_primary_metric: bool
    aggregation_mode: AggregationMode
    default_value_json: Any
    validation_json: dict[str, Any]
    sort_order: int
    is_archived: bool
    created_at_utc: datetime
    updated_at_utc: datetime
    version: int


class TrackerCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    workspace_id: uuid.UUID | None = None
    category_id: uuid.UUID | None = None
    template_key: str | None = Field(default=None, max_length=64)
    name: str = Field(..., min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=400)
    icon: str = "activity"
    color_token: str = "indigo"
    entry_mode: EntryMode = "single_daily"
    tracking_mode: TrackingMode = "manual_input"
    target_config_json: dict[str, Any] | None = None
    schedule_json: dict[str, Any] = Field(default_factory=lambda: {"type": "daily"})
    status_config_json: dict[str, Any] | None = None
    show_in_calendar: bool = True
    visibility: Visibility = "standard"
    rating_enabled: bool = False
    rating_config_json: dict[str, Any] | None = None
    scoring_enabled: bool = False
    scoring_weight: Decimal = Field(
        default=Decimal("10.00"), ge=Decimal("0"), max_digits=6, decimal_places=2
    )
    scoring_rule_type: ScoringRuleType | None = None
    scoring_config_json: dict[str, Any] | None = None
    connector_key: str | None = Field(default=None, max_length=40)
    sort_order: int = Field(default=0, ge=0, le=10000)
    fields: list[TrackerFieldCreate] = Field(default_factory=list, max_length=20)
    confirm_private_scoring: bool = False

    @field_validator("name")
    @classmethod
    def check_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("name must not be blank")
        return cleaned

    @field_validator("icon")
    @classmethod
    def check_icon(cls, value: str) -> str:
        if not is_valid_icon(value):
            raise ValueError("icon is not in the supported Lucide icon allowlist")
        return value

    @field_validator("color_token")
    @classmethod
    def check_color(cls, value: str) -> str:
        if not is_valid_color_token(value):
            raise ValueError("color_token must be an allowed token name or #RRGGBB hex")
        return value


class TrackerUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int = Field(..., ge=1)
    workspace_id: uuid.UUID | None = None
    category_id: uuid.UUID | None = None
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=400)
    icon: str | None = None
    color_token: str | None = None
    entry_mode: EntryMode | None = None
    tracking_mode: TrackingMode | None = None
    target_config_json: dict[str, Any] | None = None
    schedule_json: dict[str, Any] | None = None
    status_config_json: dict[str, Any] | None = None
    show_in_calendar: bool | None = None
    visibility: Visibility | None = None
    rating_enabled: bool | None = None
    rating_config_json: dict[str, Any] | None = None
    scoring_enabled: bool | None = None
    scoring_weight: Decimal | None = Field(
        default=None, ge=Decimal("0"), max_digits=6, decimal_places=2
    )
    scoring_rule_type: ScoringRuleType | None = None
    scoring_config_json: dict[str, Any] | None = None
    sort_order: int | None = Field(default=None, ge=0, le=10000)
    confirm_private_scoring: bool = False

    @field_validator("name")
    @classmethod
    def check_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("name must not be blank")
        return cleaned

    @field_validator("icon")
    @classmethod
    def check_icon(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if not is_valid_icon(value):
            raise ValueError("icon is not in the supported Lucide icon allowlist")
        return value

    @field_validator("color_token")
    @classmethod
    def check_color(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if not is_valid_color_token(value):
            raise ValueError("color_token must be an allowed token name or #RRGGBB hex")
        return value


class TrackerRead(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    workspace_id: uuid.UUID | None
    category_id: uuid.UUID | None
    template_key: str | None
    name: str
    description: str | None
    icon: str
    color_token: str
    entry_mode: EntryMode
    tracking_mode: TrackingMode
    target_config_json: dict[str, Any] | None
    schedule_json: dict[str, Any]
    status_config_json: dict[str, Any]
    show_in_calendar: bool
    visibility: Visibility
    rating_enabled: bool
    rating_config_json: dict[str, Any] | None
    scoring_enabled: bool
    scoring_weight: Decimal
    scoring_rule_type: ScoringRuleType | None
    scoring_config_json: dict[str, Any] | None
    connector_key: str | None
    sort_order: int
    is_archived: bool
    archived_at_utc: datetime | None
    entry_count: int = 0
    created_at_utc: datetime
    updated_at_utc: datetime
    version: int
    fields: list[TrackerFieldRead] = Field(default_factory=list)

    @field_serializer("scoring_weight")
    def serialize_weight(self, value: Decimal) -> str:
        return f"{value:.2f}"


class TrackerEntryCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    record_date: date | None = None
    occurred_at_utc: datetime | None = None
    values_json: dict[str, Any]
    status_override_key: str | None = Field(default=None, max_length=40)
    notes: str | None = Field(default=None, max_length=4000)
    source: EntrySource = "manual"
    client_entry_id: str | None = Field(default=None, min_length=1, max_length=64)

    @field_validator("occurred_at_utc")
    @classmethod
    def reject_naive_datetime(cls, value: datetime | None) -> datetime | None:
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("occurred_at_utc must be timezone-aware (UTC ISO-8601).")
        return value


class TrackerEntryUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int = Field(..., ge=1)
    record_date: date | None = None
    occurred_at_utc: datetime | None = None
    values_json: dict[str, Any] | None = None
    status_override_key: str | None = Field(default=None, max_length=40)
    notes: str | None = Field(default=None, max_length=4000)

    @field_validator("occurred_at_utc")
    @classmethod
    def reject_naive_datetime(cls, value: datetime | None) -> datetime | None:
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("occurred_at_utc must be timezone-aware (UTC ISO-8601).")
        return value


class TrackerEntryRead(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    tracker_id: uuid.UUID
    record_date: date
    occurred_at_utc: datetime
    values_json: dict[str, Any]
    primary_numeric_value: Decimal | None
    primary_boolean_value: bool | None
    target_snapshot_json: dict[str, Any] | None
    completion_ratio: Decimal | None
    computed_status_key: str
    status_override_key: str | None
    notes: str | None
    source: EntrySource
    client_entry_id: str | None
    created_at_utc: datetime
    updated_at_utc: datetime
    version: int

    @field_serializer("primary_numeric_value", "completion_ratio")
    def serialize_decimal(self, value: Decimal | None) -> str | None:
        if value is None:
            return None
        return f"{value:f}"


class PaginatedEntriesRead(BaseModel):
    items: list[TrackerEntryRead]
    next_cursor: str | None = None


class RatingPreviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rating_config_json: dict[str, Any]
    test_value: Any = None
    unit: str | None = Field(default=None, max_length=20)
    field_type: FieldType | None = None
    tracking_mode: TrackingMode = "manual_input"
    is_exempt: bool = False
    entry_count: int = Field(default=1, ge=0, le=1000)
    achieved_count: int | None = Field(default=None, ge=0, le=1000)


class RatingPreviewResponse(BaseModel):
    valid: bool
    normalized_config: dict[str, Any]
    computed_rating: str | None
    rating_scale_max: str | None
    explanation: dict[str, Any]
