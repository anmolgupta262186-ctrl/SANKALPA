"""Pydantic schemas for Scoring v2.0.0, formula versions, and breakdowns."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_serializer, field_validator

from app.modules.scoring.validator import FORMULA_VERSION_RE

ScoringDataStatus = Literal["logged", "partial", "rest_exempt", "missing", "not_scheduled"]
MissingPolicy = Literal["normalize_active", "neutral_baseline", "zero_unlogged"]


class FormulaVersionRead(BaseModel):
    version: str
    name: str
    description: str
    rubric_definition_json: dict[str, Any]
    is_system: bool
    is_active: bool = False
    is_deprecated: bool
    released_at_utc: datetime


class FormulaVersionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: str = Field(..., min_length=5, max_length=20)
    name: str = Field(..., min_length=1, max_length=120)
    description: str = Field(..., min_length=1, max_length=1000)
    rubric_definition_json: dict[str, Any]
    activate: bool = False

    @field_validator("version")
    @classmethod
    def check_version(cls, value: str) -> str:
        cleaned = value.strip()
        if not FORMULA_VERSION_RE.match(cleaned):
            raise ValueError("version must follow semver format like v2.1.0 or v2.1.0-custom")
        return cleaned

    @field_validator("name", "description")
    @classmethod
    def check_not_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field must not be blank")
        return cleaned


class GroupScoreSummaryRead(BaseModel):
    group_id: str | None = None
    group_name: str
    score: str | None = None
    coverage_pct: str
    active_count: int
    scheduled_count: int
    is_valid: bool


class TrackerScoreSnapshotRead(BaseModel):
    id: uuid.UUID | None = None
    tracker_id: uuid.UUID | None = None
    tracker_name_snapshot: str
    weight_snapshot: Decimal
    rule_type_snapshot: str
    score: Decimal | None = None
    data_status: ScoringDataStatus
    inputs_snapshot_json: dict[str, Any] = Field(default_factory=dict)

    @field_serializer("weight_snapshot")
    def ser_weight(self, value: Decimal) -> str:
        return f"{value:.2f}"

    @field_serializer("score")
    def ser_score(self, value: Decimal | None) -> str | None:
        return f"{value:.2f}" if value is not None else None


class DailyScoreRead(BaseModel):
    id: uuid.UUID | None = None
    persisted: bool
    record_date: date
    formula_version: str
    total_score: Decimal | None = None
    coverage_pct: Decimal
    min_coverage_pct_snapshot: Decimal
    active_trackers_count: int
    scheduled_scored_count: int
    partial_count: int = 0
    opted_in_trackers_count: int = 0
    is_valid_day: bool
    output_quality_index: Decimal | None = None
    consistency_index_14d: Decimal | None = None
    missing_policy_used: str
    config_snapshot_json: dict[str, Any] = Field(default_factory=dict)
    workspace_summaries: list[GroupScoreSummaryRead] = Field(default_factory=list)
    category_summaries: list[GroupScoreSummaryRead] = Field(default_factory=list)
    tracker_snapshots: list[TrackerScoreSnapshotRead] = Field(default_factory=list)
    is_current: bool = True
    computed_at_utc: datetime | None = None

    @field_serializer("total_score", "output_quality_index", "consistency_index_14d")
    def ser_opt_pct(self, value: Decimal | None) -> str | None:
        return f"{value:.2f}" if value is not None else None

    @field_serializer("coverage_pct", "min_coverage_pct_snapshot")
    def ser_pct(self, value: Decimal) -> str:
        return f"{value:.2f}"


class RecalculateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    from_date: date
    to_date: date
    formula_version: str | None = None


class RecalculateResponse(BaseModel):
    from_date: date
    to_date: date
    formula_version: str
    recalculated_dates: int
    superseded_count: int
    created_count: int
    scores: list[DailyScoreRead]


class ValidateScoringRuleRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tracker_id: uuid.UUID | None = None
    tracking_mode: Literal["manual_input", "yes_no"] = "manual_input"
    scoring_rule_type: str
    scoring_config_json: dict[str, Any]
    test_values: dict[str, Any] | None = None


class ValidateScoringRuleResponse(BaseModel):
    valid: bool
    normalized_config: dict[str, Any]
    preview_score: str | None = None
    preview_status: str | None = None
    preview_explanation: str | None = None
    overlap_warnings: list[str] = Field(default_factory=list)
