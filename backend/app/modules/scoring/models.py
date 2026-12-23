from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column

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


class ScoringFormulaVersion(Base):
    """Immutable versioned scoring formula metadata (DATABASE.md §3.9 #20)."""

    __tablename__ = "scoring_formula_versions"

    version: Mapped[str] = mapped_column(String(20), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    rubric_definition_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    is_deprecated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    released_at_utc: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False)
