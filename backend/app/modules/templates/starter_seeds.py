"""Canonical 10 system starter tracker templates (ARD-01, ARD-04, ARD-05, ARD-15).

Seeded into `tracker_templates` by migration `0002b_configurable_platform_core`.
All templates default to `visibility='standard'`, `rating_enabled=False`, and
`scoring_enabled=False` (explicit opt-in only per ARD-05 #5) and carry zero
personal entries. Numeric targets are editable starting suggestions (OD-08).
"""

import uuid
from datetime import UTC, datetime
from typing import Any

STARTER_TEMPLATE_NAMESPACE = uuid.UUID("c7f19f8c-5b3f-4b92-8e4c-0d9c8e1a2b3c")
SEED_TIMESTAMP_UTC = datetime(2026, 12, 21, 0, 0, 0, tzinfo=UTC)


def _seed_id(template_key: str) -> uuid.UUID:
    return uuid.uuid5(STARTER_TEMPLATE_NAMESPACE, template_key)


def _default_status_config() -> dict[str, Any]:
    return {
        "complete": {
            "label": "On Track",
            "status_kind": "complete",
            "color_token": "emerald",
        },
        "partial": {
            "label": "Partial",
            "status_kind": "partial",
            "color_token": "amber",
        },
        "missed": {
            "label": "Missed",
            "status_kind": "missed",
            "color_token": "rose",
        },
        "neutral": {
            "label": "Rest / Neutral",
            "status_kind": "neutral",
            "color_token": "slate",
        },
        "unlogged": {
            "label": "Unlogged",
            "status_kind": "unlogged",
            "color_token": "#1F2631",
        },
    }


def _field(
    field_key: str,
    label: str,
    field_type: str,
    sort_order: int,
    *,
    unit: str | None = None,
    is_required: bool = False,
    is_primary_metric: bool = False,
    aggregation_mode: str = "sum",
    default_value_json: Any = None,
    validation_json: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "field_key": field_key,
        "label": label,
        "field_type": field_type,
        "unit": unit,
        "is_required": is_required,
        "is_primary_metric": is_primary_metric,
        "aggregation_mode": aggregation_mode,
        "default_value_json": default_value_json,
        "validation_json": validation_json if validation_json is not None else {},
        "sort_order": sort_order,
    }


def _definition(
    *,
    entry_mode: str,
    fields: list[dict[str, Any]],
    scoring_rule_type: str,
    scoring_config_json: dict[str, Any],
    connector_key: str | None = None,
    schedule_json: dict[str, Any] | None = None,
    status_config_json: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "entry_mode": entry_mode,
        "tracking_mode": "manual_input",
        "target_config_json": None,
        "schedule_json": schedule_json if schedule_json is not None else {"type": "daily"},
        "status_config_json": (
            status_config_json if status_config_json is not None else _default_status_config()
        ),
        "show_in_calendar": True,
        "visibility": "standard",
        "rating_enabled": False,
        "rating_config_json": None,
        "scoring_enabled": False,
        "scoring_weight": "10.00",
        "scoring_rule_type": scoring_rule_type,
        "scoring_config_json": scoring_config_json,
        "connector_key": connector_key,
        "fields": fields,
    }


def _seed_row(
    template_key: str,
    name: str,
    description: str,
    icon: str,
    suggested_workspace_name: str,
    definition_json: dict[str, Any],
) -> dict[str, Any]:
    return {
        "id": _seed_id(template_key),
        "user_id": None,
        "template_key": template_key,
        "scope": "system_starter",
        "name": name,
        "description": description,
        "icon": icon,
        "suggested_workspace_name": suggested_workspace_name,
        "definition_json": definition_json,
        "is_archived": False,
        "created_at_utc": SEED_TIMESTAMP_UTC,
        "updated_at_utc": SEED_TIMESTAMP_UTC,
        "version": 1,
    }


STARTER_TEMPLATE_SEEDS: list[dict[str, Any]] = [
    _seed_row(
        template_key="starter.study_productivity",
        name="Study & Deep Work",
        description=(
            "Track focused study sessions, work type, focus quality, and subject notes "
            "with multi-entry daily logging."
        ),
        icon="book-open",
        suggested_workspace_name="Learning & Work",
        definition_json=_definition(
            entry_mode="multi_entry",
            scoring_rule_type="composite_weighted",
            scoring_config_json={
                "components": [
                    {
                        "field_key": "focused_minutes",
                        "rule_type": "threshold_linear",
                        "weight_pct": "80.00",
                        "target": "240",
                    },
                    {
                        "field_key": "focus_quality",
                        "rule_type": "scale_linear",
                        "weight_pct": "20.00",
                        "min": "1",
                        "max": "5",
                    },
                ]
            },
            fields=[
                _field(
                    "focused_minutes",
                    "Focused Minutes",
                    "duration",
                    0,
                    unit="min",
                    is_required=True,
                    is_primary_metric=True,
                    aggregation_mode="sum",
                    validation_json={"min_minutes": 1, "max_minutes": 1440},
                ),
                _field(
                    "session_type",
                    "Session Type",
                    "select",
                    1,
                    aggregation_mode="count",
                    validation_json={
                        "options": [
                            {"key": "deep_work", "label": "Deep Work"},
                            {"key": "practice", "label": "Practice / Problems"},
                            {"key": "review", "label": "Review"},
                            {"key": "lecture", "label": "Lecture / Reading"},
                        ]
                    },
                ),
                _field(
                    "focus_quality",
                    "Focus Quality",
                    "rating",
                    2,
                    aggregation_mode="avg",
                    validation_json={"min": 1, "max": 5},
                ),
                _field(
                    "dsa_outcome",
                    "DSA Outcome",
                    "select",
                    3,
                    aggregation_mode="latest",
                    validation_json={
                        "options": [
                            {"key": "solved_solo", "label": "Solved Independently"},
                            {"key": "solved_hint", "label": "Solved with Hint"},
                            {"key": "upsolved", "label": "Upsolved / Studied"},
                            {"key": "not_applicable", "label": "Not Applicable"},
                        ]
                    },
                ),
                _field(
                    "subject",
                    "Subject / Topic",
                    "text",
                    4,
                    aggregation_mode="latest",
                    validation_json={"max_length": 200},
                ),
            ],
        ),
    ),
    _seed_row(
        template_key="starter.digital_discipline",
        name="Digital Discipline",
        description=(
            "Monitor daily distracting screen time, late-night usage, and app limits hit. "
            "Ready for optional Android UsageStatsManager telemetry."
        ),
        icon="smartphone",
        suggested_workspace_name="Digital Wellbeing",
        definition_json=_definition(
            entry_mode="single_daily",
            connector_key="android_app_usage",
            scoring_rule_type="cap_decay",
            scoring_config_json={
                "field_key": "distracting_minutes",
                "limit": "60",
                "hard_cap": "180",
            },
            fields=[
                _field(
                    "distracting_minutes",
                    "Distracting Screen Time",
                    "duration",
                    0,
                    unit="min",
                    is_required=True,
                    is_primary_metric=True,
                    aggregation_mode="sum",
                    validation_json={"min_minutes": 0, "max_minutes": 1440},
                ),
                _field(
                    "late_night_minutes",
                    "Late-Night Screen Time",
                    "duration",
                    1,
                    unit="min",
                    aggregation_mode="sum",
                    validation_json={"min_minutes": 0, "max_minutes": 720},
                ),
                _field(
                    "app_limits_hit",
                    "App Limits Hit",
                    "number",
                    2,
                    unit="count",
                    aggregation_mode="sum",
                    validation_json={"min": "0", "max": "100", "decimals": 0},
                ),
            ],
        ),
    ),
    _seed_row(
        template_key="starter.nutrition",
        name="Nutrition & Hydration",
        description=(
            "Log meals, calories, optional macros, and water intake manually with zero "
            "external nutrition database dependency."
        ),
        icon="utensils",
        suggested_workspace_name="Health & Wellness",
        definition_json=_definition(
            entry_mode="multi_entry",
            scoring_rule_type="composite_weighted",
            scoring_config_json={
                "components": [
                    {
                        "field_key": "calories",
                        "rule_type": "target_band",
                        "weight_pct": "40.00",
                        "min_target": "1980",
                        "max_target": "2420",
                    },
                    {
                        "field_key": "protein_g",
                        "rule_type": "threshold_linear",
                        "weight_pct": "40.00",
                        "target": "120",
                    },
                    {
                        "field_key": "water_ml",
                        "rule_type": "threshold_linear",
                        "weight_pct": "20.00",
                        "target": "3000",
                    },
                ]
            },
            fields=[
                _field(
                    "meal_type",
                    "Meal Type",
                    "select",
                    0,
                    aggregation_mode="count",
                    validation_json={
                        "options": [
                            {"key": "breakfast", "label": "Breakfast"},
                            {"key": "lunch", "label": "Lunch"},
                            {"key": "snacks", "label": "Snacks"},
                            {"key": "dinner", "label": "Dinner"},
                        ]
                    },
                ),
                _field(
                    "calories",
                    "Calories",
                    "number",
                    1,
                    unit="kcal",
                    aggregation_mode="sum",
                    validation_json={"min": "0", "max": "10000", "decimals": 0},
                ),
                _field(
                    "protein_g",
                    "Protein",
                    "number",
                    2,
                    unit="g",
                    is_primary_metric=True,
                    aggregation_mode="sum",
                    validation_json={"min": "0", "max": "500", "decimals": 2},
                ),
                _field(
                    "carbs_g",
                    "Carbohydrates",
                    "number",
                    3,
                    unit="g",
                    aggregation_mode="sum",
                    validation_json={"min": "0", "max": "1500", "decimals": 2},
                ),
                _field(
                    "fat_g",
                    "Fat",
                    "number",
                    4,
                    unit="g",
                    aggregation_mode="sum",
                    validation_json={"min": "0", "max": "500", "decimals": 2},
                ),
                _field(
                    "water_ml",
                    "Water Intake",
                    "number",
                    5,
                    unit="ml",
                    aggregation_mode="sum",
                    validation_json={"min": "0", "max": "10000", "decimals": 0},
                ),
                _field(
                    "meal_quality",
                    "Meal Quality",
                    "select",
                    6,
                    aggregation_mode="latest",
                    validation_json={
                        "options": [
                            {"key": "whole_food", "label": "Whole Food"},
                            {"key": "balanced", "label": "Balanced"},
                            {"key": "processed", "label": "Processed"},
                            {"key": "junk", "label": "Junk / Treat"},
                        ]
                    },
                ),
            ],
        ),
    ),
    _seed_row(
        template_key="starter.fitness_activity",
        name="Fitness & Activity",
        description=(
            "Log workouts, daily steps, perceived exertion, and bodyweight with rest-day "
            "exemption compatibility."
        ),
        icon="dumbbell",
        suggested_workspace_name="Health & Wellness",
        definition_json=_definition(
            entry_mode="multi_entry",
            scoring_rule_type="threshold_linear",
            scoring_config_json={
                "field_key": "workout_minutes",
                "target": "45",
            },
            fields=[
                _field(
                    "workout_minutes",
                    "Workout Duration",
                    "duration",
                    0,
                    unit="min",
                    is_primary_metric=True,
                    aggregation_mode="sum",
                    validation_json={"min_minutes": 0, "max_minutes": 720},
                ),
                _field(
                    "steps",
                    "Steps",
                    "number",
                    1,
                    unit="steps",
                    aggregation_mode="sum",
                    validation_json={"min": "0", "max": "100000", "decimals": 0},
                ),
                _field(
                    "rpe",
                    "Effort (RPE)",
                    "rating",
                    2,
                    aggregation_mode="avg",
                    validation_json={"min": 1, "max": 10},
                ),
                _field(
                    "bodyweight_kg",
                    "Bodyweight",
                    "number",
                    3,
                    unit="kg",
                    aggregation_mode="latest",
                    validation_json={"min": "20", "max": "400", "decimals": 2},
                ),
            ],
        ),
    ),
    _seed_row(
        template_key="starter.sleep_recovery",
        name="Sleep & Recovery",
        description=(
            "Record sleep duration, bedtime, sleep quality, and morning recovery score "
            "attributed to wake-up date."
        ),
        icon="moon",
        suggested_workspace_name="Health & Wellness",
        definition_json=_definition(
            entry_mode="single_daily",
            scoring_rule_type="target_band",
            scoring_config_json={
                "field_key": "sleep_minutes",
                "min_target": "420",
                "max_target": "540",
            },
            fields=[
                _field(
                    "sleep_minutes",
                    "Sleep Duration",
                    "duration",
                    0,
                    unit="min",
                    is_required=True,
                    is_primary_metric=True,
                    aggregation_mode="latest",
                    validation_json={"min_minutes": 0, "max_minutes": 1440},
                ),
                _field(
                    "bedtime",
                    "Bedtime",
                    "time_of_day",
                    1,
                    aggregation_mode="latest",
                    validation_json={},
                ),
                _field(
                    "sleep_quality",
                    "Sleep Quality",
                    "rating",
                    2,
                    aggregation_mode="latest",
                    validation_json={"min": 1, "max": 5},
                ),
                _field(
                    "recovery",
                    "Morning Recovery",
                    "rating",
                    3,
                    aggregation_mode="latest",
                    validation_json={"min": 1, "max": 5},
                ),
            ],
        ),
    ),
    _seed_row(
        template_key="starter.personal_habits",
        name="Personal Habits Checklist",
        description=(
            "Track a daily checklist of build and avoid habits with editable weights and "
            "non-destructive history."
        ),
        icon="check-square",
        suggested_workspace_name="Daily Habits",
        definition_json=_definition(
            entry_mode="single_daily",
            scoring_rule_type="checklist_ratio",
            scoring_config_json={
                "field_key": "daily_habits",
                "core_weight": "1.50",
                "standard_weight": "1.00",
            },
            fields=[
                _field(
                    "daily_habits",
                    "Daily Habits",
                    "checklist",
                    0,
                    is_required=True,
                    is_primary_metric=True,
                    aggregation_mode="latest",
                    validation_json={
                        "items": [
                            {"id": "morning_hydration", "label": "Morning Water", "is_core": False},
                            {"id": "reading_20m", "label": "Read 20 Minutes", "is_core": True},
                            {"id": "no_doomscroll", "label": "No Doomscrolling", "is_core": True},
                        ]
                    },
                ),
            ],
        ),
    ),
    _seed_row(
        template_key="starter.financial_discipline",
        name="Expenses & Financial Discipline",
        description=(
            "Track manual expenses by category, need/want/impulse classification, and "
            "payment method with exact decimal arithmetic."
        ),
        icon="wallet",
        suggested_workspace_name="Finance",
        definition_json=_definition(
            entry_mode="multi_entry",
            scoring_rule_type="cap_decay",
            scoring_config_json={
                "field_key": "amount",
                "limit": "300.00",
                "hard_cap": "1000.00",
            },
            fields=[
                _field(
                    "amount",
                    "Amount",
                    "currency",
                    0,
                    unit="INR",
                    is_required=True,
                    is_primary_metric=True,
                    aggregation_mode="sum",
                    validation_json={"currency_code": "INR", "min": "0", "decimals": 2},
                ),
                _field(
                    "category",
                    "Category",
                    "select",
                    1,
                    aggregation_mode="count",
                    validation_json={
                        "options": [
                            {"key": "food", "label": "Food & Dining"},
                            {"key": "transport", "label": "Transport"},
                            {"key": "groceries", "label": "Groceries"},
                            {"key": "utilities", "label": "Bills & Utilities"},
                            {"key": "education", "label": "Education"},
                            {"key": "health", "label": "Health"},
                            {"key": "shopping", "label": "Shopping"},
                            {"key": "other", "label": "Other"},
                        ]
                    },
                ),
                _field(
                    "spend_type",
                    "Spend Type",
                    "select",
                    2,
                    aggregation_mode="count",
                    validation_json={
                        "options": [
                            {"key": "need", "label": "Need"},
                            {"key": "want", "label": "Want"},
                            {"key": "impulse", "label": "Impulse"},
                        ]
                    },
                ),
                _field(
                    "payment_method",
                    "Payment Method",
                    "select",
                    3,
                    aggregation_mode="count",
                    validation_json={
                        "options": [
                            {"key": "upi", "label": "UPI"},
                            {"key": "card", "label": "Card"},
                            {"key": "cash", "label": "Cash"},
                            {"key": "bank_transfer", "label": "Bank Transfer"},
                        ]
                    },
                ),
            ],
        ),
    ),
    _seed_row(
        template_key="starter.goal_completion",
        name="Goal Completion",
        description=(
            "Optional goal tracker for daily milestones, horizon, priority, progress "
            "percentage, and completion status."
        ),
        icon="target",
        suggested_workspace_name="Planning",
        definition_json=_definition(
            entry_mode="multi_entry",
            scoring_rule_type="checklist_ratio",
            scoring_config_json={
                "field_key": "is_done",
                "priority_field_key": "horizon_priority",
            },
            fields=[
                _field(
                    "goal_title",
                    "Goal Title",
                    "text",
                    0,
                    is_required=True,
                    aggregation_mode="latest",
                    validation_json={"min_length": 1, "max_length": 200},
                ),
                _field(
                    "horizon_priority",
                    "Horizon & Priority",
                    "select",
                    1,
                    aggregation_mode="count",
                    validation_json={
                        "options": [
                            {"key": "daily_high", "label": "Daily · High"},
                            {"key": "daily_normal", "label": "Daily · Normal"},
                            {"key": "weekly_milestone", "label": "Weekly Milestone"},
                            {"key": "long_term", "label": "Long-Term"},
                        ]
                    },
                ),
                _field(
                    "progress_pct",
                    "Progress",
                    "number",
                    2,
                    unit="%",
                    is_primary_metric=True,
                    aggregation_mode="avg",
                    validation_json={"min": "0", "max": "100", "decimals": 2},
                ),
                _field(
                    "is_done",
                    "Completed",
                    "boolean",
                    3,
                    aggregation_mode="count",
                    default_value_json=False,
                    validation_json={},
                ),
            ],
        ),
    ),
    _seed_row(
        template_key="starter.time_management",
        name="Time Management",
        description=(
            "Track morning planning discipline, planned-vs-actual execution percentage, "
            "and distractions per hour."
        ),
        icon="clock",
        suggested_workspace_name="Learning & Work",
        definition_json=_definition(
            entry_mode="single_daily",
            scoring_rule_type="composite_weighted",
            scoring_config_json={
                "components": [
                    {
                        "field_key": "planned_vs_actual_pct",
                        "rule_type": "threshold_linear",
                        "weight_pct": "70.00",
                        "target": "100",
                    },
                    {
                        "field_key": "distractions_per_hour",
                        "rule_type": "cap_decay",
                        "weight_pct": "30.00",
                        "limit": "2",
                        "hard_cap": "10",
                    },
                ]
            },
            fields=[
                _field(
                    "morning_plan_time",
                    "Morning Plan Time",
                    "time_of_day",
                    0,
                    aggregation_mode="latest",
                    validation_json={},
                ),
                _field(
                    "planned_vs_actual_pct",
                    "Planned vs Actual",
                    "number",
                    1,
                    unit="%",
                    is_primary_metric=True,
                    aggregation_mode="latest",
                    validation_json={"min": "0", "max": "200", "decimals": 2},
                ),
                _field(
                    "distractions_per_hour",
                    "Distractions per Hour",
                    "number",
                    2,
                    unit="count/hr",
                    aggregation_mode="latest",
                    validation_json={"min": "0", "max": "60", "decimals": 2},
                ),
            ],
        ),
    ),
    _seed_row(
        template_key="starter.self_discipline_reflection",
        name="Self-Discipline Check-In",
        description=(
            "Quick daily honesty check, mood and energy ratings, and short wins/friction "
            "reflection notes."
        ),
        icon="sparkles",
        suggested_workspace_name="Reflections",
        definition_json=_definition(
            entry_mode="single_daily",
            scoring_rule_type="binary",
            scoring_config_json={
                "field_key": "honesty_check_done",
                "target_value": True,
            },
            fields=[
                _field(
                    "honesty_check_done",
                    "Honesty Check Completed",
                    "boolean",
                    0,
                    is_required=True,
                    is_primary_metric=True,
                    aggregation_mode="latest",
                    default_value_json=False,
                    validation_json={},
                ),
                _field(
                    "mood",
                    "Mood",
                    "rating",
                    1,
                    aggregation_mode="latest",
                    validation_json={"min": 1, "max": 5},
                ),
                _field(
                    "energy",
                    "Energy",
                    "rating",
                    2,
                    aggregation_mode="latest",
                    validation_json={"min": 1, "max": 5},
                ),
                _field(
                    "wins_friction",
                    "Wins & Friction",
                    "text",
                    3,
                    aggregation_mode="latest",
                    validation_json={"max_length": 4000},
                ),
            ],
        ),
    ),
]
