import re
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_serializer, field_validator

from app.core.timezones import validate_iana_timezone

MissingPolicy = Literal["normalize_active", "neutral_baseline", "zero_unlogged"]

_HHMM_RE = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d$")
_ISO_CURRENCY_RE = re.compile(r"^[A-Z]{3}$")


def _validate_hhmm(value: str) -> str:
    if not _HHMM_RE.match(value):
        raise ValueError("Time must use 24-hour HH:MM format")
    return value


class StudyProductivityTargets(BaseModel):
    model_config = ConfigDict(extra="forbid")

    study_target_minutes: int = Field(..., ge=15, le=960)
    deep_work_ratio_target: float = Field(..., gt=0, le=1)


class DigitalDisciplineTargets(BaseModel):
    model_config = ConfigDict(extra="forbid")

    distracting_daily_limit_min: int = Field(..., ge=0, le=720)
    distracting_hard_cap_min: int = Field(..., ge=15, le=1440)
    late_night_limit_min: int = Field(..., ge=0, le=240)

    @field_validator("distracting_hard_cap_min")
    @classmethod
    def check_cap_ge_limit(cls, cap: int, info: object) -> int:
        data = getattr(info, "data", {})
        limit = data.get("distracting_daily_limit_min")
        if isinstance(limit, int) and cap <= limit:
            raise ValueError(
                "distracting_hard_cap_min must be greater than distracting_daily_limit_min"
            )
        return cap


class NutritionTargets(BaseModel):
    model_config = ConfigDict(extra="forbid")

    calories_target: int = Field(..., ge=800, le=8000)
    calories_tolerance_pct: float = Field(..., ge=0.02, le=0.50)
    protein_target_g: int = Field(..., ge=20, le=400)
    water_target_ml: int = Field(..., ge=500, le=10000)
    junk_meals_max: int = Field(..., ge=0, le=10)


class FitnessActivityTargets(BaseModel):
    model_config = ConfigDict(extra="forbid")

    workout_target_minutes: int = Field(..., ge=10, le=300)
    steps_target: int = Field(..., ge=1000, le=50000)


class SleepRecoveryTargets(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sleep_target_minutes: int = Field(..., ge=240, le=720)
    sleep_min_full_minutes: int = Field(..., ge=240, le=720)
    sleep_max_full_minutes: int = Field(..., ge=300, le=840)
    target_bedtime_local: str
    bedtime_tolerance_min: int = Field(..., ge=5, le=180)

    @field_validator("target_bedtime_local")
    @classmethod
    def check_bedtime(cls, value: str) -> str:
        return _validate_hhmm(value)

    @field_validator("sleep_max_full_minutes")
    @classmethod
    def check_sleep_band(cls, max_min: int, info: object) -> int:
        data = getattr(info, "data", {})
        min_min = data.get("sleep_min_full_minutes")
        if isinstance(min_min, int) and max_min < min_min:
            raise ValueError("sleep_max_full_minutes must be >= sleep_min_full_minutes")
        return max_min


class FinancialDisciplineTargets(BaseModel):
    model_config = ConfigDict(extra="forbid")

    daily_spend_target: Decimal = Field(..., gt=Decimal("0"), max_digits=12, decimal_places=2)

    @field_serializer("daily_spend_target")
    def serialize_decimal(self, value: Decimal) -> str:
        return f"{value:.2f}"


class GoalCompletionTargets(BaseModel):
    model_config = ConfigDict(extra="forbid")

    max_pinned_daily_goals: int = Field(..., ge=1, le=10)


class TimeManagementTargets(BaseModel):
    model_config = ConfigDict(extra="forbid")

    morning_plan_cutoff_local: str
    max_distractions_per_hour: int = Field(..., ge=0, le=20)

    @field_validator("morning_plan_cutoff_local")
    @classmethod
    def check_cutoff(cls, value: str) -> str:
        return _validate_hhmm(value)


class PersonalHabitsTargets(BaseModel):
    model_config = ConfigDict(extra="forbid")

    core_habit_weight: float = Field(default=1.5, ge=1.0, le=3.0)


class SelfDisciplineConsistencyTargets(BaseModel):
    model_config = ConfigDict(extra="forbid")

    min_valid_categories: int = Field(default=5, ge=1, le=10)


class ScoringTargets(BaseModel):
    """Editable per-user configurable targets across all 10 scoring categories (OD-08)."""

    model_config = ConfigDict(extra="forbid")

    study_productivity: StudyProductivityTargets
    digital_discipline: DigitalDisciplineTargets
    nutrition: NutritionTargets
    fitness_activity: FitnessActivityTargets
    sleep_recovery: SleepRecoveryTargets
    personal_habits: PersonalHabitsTargets = Field(default_factory=PersonalHabitsTargets)
    financial_discipline: FinancialDisciplineTargets
    goal_completion: GoalCompletionTargets
    time_management: TimeManagementTargets
    self_discipline_consistency: SelfDisciplineConsistencyTargets = Field(
        default_factory=SelfDisciplineConsistencyTargets
    )


class SettingsRead(BaseModel):
    """Public settings DTO — explicitly excludes vault_passcode_hash and vault_kdf_salt."""

    user_id: uuid.UUID
    display_name: str
    email: str
    timezone: str
    currency: str
    week_start_day: int
    targets_json: ScoringTargets
    active_formula_version: str
    scoring_missing_policy: MissingPolicy
    scoring_min_coverage_pct: Decimal
    gamification_enabled: bool
    hide_private_mode: bool
    vault_enabled: bool
    vault_autolock_seconds: int
    vault_include_restraint_signal: bool
    updated_at_utc: datetime
    version: int

    @field_serializer("scoring_min_coverage_pct")
    def serialize_min_cov(self, value: Decimal) -> str:
        return f"{value:.2f}"


class SettingsUpdate(BaseModel):
    """Optimistic-concurrency PATCH payload for user settings."""

    model_config = ConfigDict(extra="forbid")

    version: int = Field(..., ge=1)
    display_name: str | None = Field(default=None, min_length=1, max_length=120)
    timezone: str | None = None
    currency: str | None = None
    week_start_day: int | None = Field(default=None, ge=0, le=6)
    targets_json: ScoringTargets | None = None
    active_formula_version: str | None = Field(default=None, min_length=1, max_length=20)
    scoring_missing_policy: MissingPolicy | None = None
    scoring_min_coverage_pct: Decimal | None = Field(
        default=None,
        ge=Decimal("0"),
        le=Decimal("100"),
        max_digits=5,
        decimal_places=2,
    )
    gamification_enabled: bool | None = None
    hide_private_mode: bool | None = None
    vault_autolock_seconds: int | None = Field(default=None, ge=30, le=3600)
    vault_include_restraint_signal: bool | None = None

    @field_validator("display_name")
    @classmethod
    def strip_display_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("display_name must not be blank")
        return cleaned

    @field_validator("timezone")
    @classmethod
    def check_timezone(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return validate_iana_timezone(value)

    @field_validator("currency")
    @classmethod
    def check_currency(cls, value: str | None) -> str | None:
        if value is None:
            return None
        upper = value.strip().upper()
        if not _ISO_CURRENCY_RE.match(upper):
            raise ValueError("currency must be a 3-letter ISO-4217 code")
        return upper
