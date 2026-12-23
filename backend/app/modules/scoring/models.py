import uuid
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    Uuid,
    false,
    text,
    true,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.timezones import utc_now
from app.models.base import Base, UTCDateTime

CANONICAL_CATEGORY_KEYS: tuple[str, ...] = (
    "study_productivity",
    "digital_discipline",
    "nutrition",
    "fitness_activity",
    "sleep_recovery",
    "personal_habits",
    "financial_discipline",
    "goal_completion",
    "time_management",
    "self_discipline_consistency",
)

FORMULA_V1_0_0_SEED: dict[str, Any] = {
    "version": "v1.0.0",
    "name": "Baseline Objective Rubric v1",
    "description": (
        "Equal-weight 10x10 objective-first scoring formula with normalize_active "
        "missing-data policy, visible partial badges, and optional opt-in Cat 10 vault signal."
    ),
    "rubric_definition_json": {
        "scale_max": 100,
        "category_max": 10,
        "min_active_categories": 5,
        "default_missing_policy": "normalize_active",
        "include_partial_categories": True,
        "study_midnight_attribution": "start_date",
        "categories": {key: {"weight": 10.0} for key in CANONICAL_CATEGORY_KEYS},
    },
    "is_deprecated": False,
    "released_at_utc": datetime(2026, 12, 21, 0, 0, 0, tzinfo=UTC),
}

FORMULA_V2_0_0_SEED: dict[str, Any] = {
    "version": "v2.0.0",
    "name": "Configurable Platform Scoring v2",
    "description": (
        "Opt-in configurable weighted scoring engine supporting all 8 declarative rules "
        "(including range_tiers and composite_weighted), configurable coverage threshold, "
        "missing-data neutrality, and immutable historical snapshots."
    ),
    "rubric_definition_json": {
        "engine": "v2_configurable",
        "scale_max": 100,
        "tracker_max": 10,
        "default_missing_policy": "normalize_active",
        "default_min_coverage_pct": "50.00",
        "include_partial": True,
        "consistency_window_days": 14,
        "consistency_min_valid_days": 5,
        "supported_rules": [
            "binary",
            "threshold_linear",
            "cap_decay",
            "target_band",
            "scale_linear",
            "checklist_ratio",
            "range_tiers",
            "composite_weighted",
        ],
        "score_bands": {"elite": 85, "strong": 70, "steady": 50},
    },
    "is_deprecated": False,
    "released_at_utc": datetime(2026, 12, 23, 0, 0, 0, tzinfo=UTC),
}


class ScoringFormulaVersion(Base):
    """Immutable versioned scoring formula metadata (DATABASE.md §3.1 #5)."""

    __tablename__ = "scoring_formula_versions"

    version: Mapped[str] = mapped_column(String(20), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    rubric_definition_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    is_deprecated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    released_at_utc: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False)


class DailyScore(Base):
    """Immutable daily overall score snapshot (DATABASE.md §3.3 #16)."""

    __tablename__ = "daily_scores"
    __table_args__ = (
        CheckConstraint(
            "total_score IS NULL OR (total_score >= 0 AND total_score <= 100)",
            name="total_score_bounds",
        ),
        CheckConstraint(
            "coverage_pct >= 0 AND coverage_pct <= 100",
            name="coverage_pct_bounds",
        ),
        CheckConstraint(
            "min_coverage_pct_snapshot >= 0 AND min_coverage_pct_snapshot <= 100",
            name="min_coverage_pct_bounds",
        ),
        CheckConstraint("active_trackers_count >= 0", name="active_trackers_count"),
        CheckConstraint("scheduled_scored_count >= 0", name="scheduled_scored_count"),
        CheckConstraint(
            "output_quality_index IS NULL OR "
            "(output_quality_index >= 0 AND output_quality_index <= 100)",
            name="output_quality_bounds",
        ),
        CheckConstraint(
            "consistency_index_14d IS NULL OR "
            "(consistency_index_14d >= 0 AND consistency_index_14d <= 100)",
            name="consistency_index_bounds",
        ),
        CheckConstraint(
            "missing_policy_used IN ('normalize_active','neutral_baseline','zero_unlogged')",
            name="missing_policy_used",
        ),
        Index(
            "uq_daily_scores_user_date_current",
            "user_id",
            "record_date",
            unique=True,
            sqlite_where=text("is_current = true"),
            postgresql_where=text("is_current = true"),
        ),
        Index("idx_daily_scores_user_date_curr", "user_id", "record_date", "is_current"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    record_date: Mapped[date] = mapped_column(Date, nullable=False)
    formula_version: Mapped[str] = mapped_column(
        String(20),
        ForeignKey("scoring_formula_versions.version"),
        nullable=False,
    )
    total_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    coverage_pct: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    min_coverage_pct_snapshot: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    active_trackers_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    scheduled_scored_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    is_valid_day: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
    )
    output_quality_index: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    consistency_index_14d: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    missing_policy_used: Mapped[str] = mapped_column(String(30), nullable=False)
    config_snapshot_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    is_current: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=true()
    )
    computed_at_utc: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, default=utc_now)


class TrackerScoreSnapshot(Base):
    """Immutable per-tracker score breakdown linked to daily_scores (DATABASE.md §3.3 #17)."""

    __tablename__ = "tracker_score_snapshots"
    __table_args__ = (
        CheckConstraint("weight_snapshot >= 0", name="weight_snapshot"),
        CheckConstraint("score IS NULL OR (score >= 0 AND score <= 10)", name="score_bounds"),
        CheckConstraint(
            "data_status IN ('logged','partial','rest_exempt','missing','not_scheduled')",
            name="data_status",
        ),
        Index("idx_tss_user_tracker", "user_id", "tracker_id", "daily_score_id"),
        Index("idx_tss_user_daily_score", "user_id", "daily_score_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    daily_score_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("daily_scores.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    tracker_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("trackers.id", ondelete="SET NULL"), nullable=True
    )
    tracker_name_snapshot: Mapped[str] = mapped_column(String(100), nullable=False)
    weight_snapshot: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    rule_type_snapshot: Mapped[str] = mapped_column(String(30), nullable=False)
    score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    data_status: Mapped[str] = mapped_column(String(20), nullable=False)
    inputs_snapshot_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
