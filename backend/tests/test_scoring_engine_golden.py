"""Golden exact-Decimal tests for Scoring v2.0.0 declarative engine & validator (SCORING.md)."""

import uuid
from datetime import date
from decimal import Decimal

import pytest

from app.core.errors import AppError
from app.modules.scoring.engine import (
    EntryData,
    TrackerDayInput,
    compute_consistency_index_14d,
    compute_daily_score,
    evaluate_tracker_day,
)
from app.modules.scoring.validator import validate_custom_formula_rubric, validate_scoring_rule
from app.modules.trackers.validator import FieldSpec


def _spec(
    key: str,
    ftype: str,
    *,
    unit: str | None = None,
    agg: str = "sum",
    val_json: dict[str, object] | None = None,
) -> FieldSpec:
    return FieldSpec(
        field_key=key,
        label=key,
        field_type=ftype,
        unit=unit,
        is_required=False,
        is_primary_metric=False,
        aggregation_mode=agg,
        validation_json=dict(val_json or {}),
    )


def _inp(
    *,
    name: str,
    rule_type: str | None,
    cfg: dict[str, object] | None,
    fields: list[FieldSpec],
    entries: list[EntryData],
    weight: Decimal = Decimal("10.00"),
    tracking_mode: str = "manual_input",
    is_scheduled: bool = True,
    is_exempt: bool = False,
    ws_name: str | None = "Core",
    cat_name: str | None = "Focus",
) -> TrackerDayInput:
    ws_id = uuid.uuid5(uuid.NAMESPACE_DNS, ws_name) if ws_name else None
    cat_id = uuid.uuid5(uuid.NAMESPACE_DNS, cat_name) if cat_name else None
    return TrackerDayInput(
        tracker_id=uuid.uuid4(),
        tracker_name=name,
        tracking_mode=tracking_mode,
        visibility="standard",
        workspace_id=ws_id,
        workspace_name=ws_name,
        category_id=cat_id,
        category_name=cat_name,
        weight=weight,
        rule_type=rule_type,
        scoring_config_json=cfg,
        fields=fields,
        is_scheduled=is_scheduled,
        is_exempt=is_exempt,
        entries=entries,
    )


def test_scoring_md_worked_example_exact_decimal() -> None:
    """SCORING.md §2.3: Study(20, 8.75) + Sleep(15, 10.00) + Reading(5, missing) -> 92.86."""
    study = _inp(
        name="Study",
        rule_type="threshold_linear",
        cfg={"field_key": "minutes", "target": "240"},
        weight=Decimal("20.00"),
        fields=[_spec("minutes", "duration", unit="min", agg="sum")],
        entries=[EntryData({"minutes": "210"}, None, "2026-12-23T10:00:00Z")],
    )
    sleep = _inp(
        name="Sleep",
        rule_type="target_band",
        cfg={"field_key": "sleep_min", "min_target": "420", "max_target": "540"},
        weight=Decimal("15.00"),
        fields=[_spec("sleep_min", "duration", unit="min", agg="latest")],
        entries=[EntryData({"sleep_min": "450"}, None, "2026-12-23T07:00:00Z")],
    )
    reading = _inp(
        name="Reading",
        rule_type="binary",
        cfg={"field_key": "achieved", "target_value": True},
        weight=Decimal("5.00"),
        tracking_mode="yes_no",
        fields=[_spec("achieved", "boolean", agg="latest")],
        entries=[],
    )

    comp = compute_daily_score(
        record_date=date(2026, 12, 23),
        formula_version="v2.0.0",
        missing_policy="normalize_active",
        min_coverage_pct=Decimal("50.00"),
        include_partial=True,
        tracker_inputs=[study, sleep, reading],
    )
    assert comp.coverage_pct == Decimal("87.50")
    assert comp.is_valid_day is True
    assert comp.total_score == Decimal("92.86")
    assert comp.active_trackers_count == 2
    assert comp.scheduled_scored_count == 3
    by_name = {r.tracker_name: r for r in comp.tracker_results}
    assert by_name["Study"].score == Decimal("8.75")
    assert by_name["Sleep"].score == Decimal("10.00")
    assert by_name["Reading"].data_status == "missing"
    assert by_name["Reading"].score is None


def test_all_8_declarative_rules_and_missing_states() -> None:
    # 1. binary (avoid habit + conflicting multi-entry yes_no partial)
    avoid = evaluate_tracker_day(
        _inp(
            name="No Junk",
            rule_type="binary",
            cfg={"field_key": "achieved", "target_value": False},
            tracking_mode="yes_no",
            fields=[_spec("achieved", "boolean", agg="latest")],
            entries=[EntryData({"achieved": False}, False, "2026-12-23T12:00:00Z")],
        )
    )
    assert avoid.score == Decimal("10.00")
    assert avoid.data_status == "logged"

    mixed = evaluate_tracker_day(
        _inp(
            name="Checkins",
            rule_type="binary",
            cfg={"field_key": "achieved", "target_value": True},
            tracking_mode="yes_no",
            fields=[_spec("achieved", "boolean", agg="count")],
            entries=[
                EntryData({"achieved": True}, True, "2026-12-23T09:00:00Z"),
                EntryData({"achieved": True}, True, "2026-12-23T12:00:00Z"),
                EntryData({"achieved": False}, False, "2026-12-23T18:00:00Z"),
            ],
        )
    )
    assert mixed.data_status == "partial"
    assert mixed.score == Decimal("6.67")

    # 2. threshold_linear clamping above target
    th = evaluate_tracker_day(
        _inp(
            name="Steps",
            rule_type="threshold_linear",
            cfg={"field_key": "steps", "target": "8000"},
            fields=[_spec("steps", "number", agg="sum")],
            entries=[EntryData({"steps": "12000"}, None, "2026-12-23T20:00:00Z")],
        )
    )
    assert th.score == Decimal("10.00")

    # 3. cap_decay inside limit, midpoint, beyond hard cap
    cd_mid = evaluate_tracker_day(
        _inp(
            name="Spend",
            rule_type="cap_decay",
            cfg={"field_key": "amount", "limit": "300.00", "hard_cap": "900.00"},
            fields=[_spec("amount", "currency", unit="INR", agg="sum")],
            entries=[
                EntryData({"amount": "200.00"}, None, "2026-12-23T10:00:00Z"),
                EntryData({"amount": "400.00"}, None, "2026-12-23T15:00:00Z"),
            ],
        )
    )
    assert cd_mid.score == Decimal("5.00")

    cd_over = evaluate_tracker_day(
        _inp(
            name="Spend Over",
            rule_type="cap_decay",
            cfg={"field_key": "amount", "limit": "300.00", "hard_cap": "900.00"},
            fields=[_spec("amount", "currency", unit="INR", agg="sum")],
            entries=[EntryData({"amount": "1500.00"}, None, "2026-12-23T10:00:00Z")],
        )
    )
    assert cd_over.score == Decimal("0.00")

    # 4. target_band time_of_day circular midnight wrap (23:30 +/- 45m -> 22:45..00:15)
    tod_cfg = validate_scoring_rule(
        "target_band",
        {"field_key": "bedtime", "target": "23:30", "tolerance": "45", "max_deviation": "120"},
        fields=[_spec("bedtime", "time_of_day", agg="latest")],
    )
    tod_in = evaluate_tracker_day(
        _inp(
            name="Bedtime",
            rule_type="target_band",
            cfg=tod_cfg,
            fields=[_spec("bedtime", "time_of_day", agg="latest")],
            entries=[EntryData({"bedtime": "00:10"}, None, "2026-12-23T00:10:00Z")],
        )
    )
    assert tod_in.score == Decimal("10.00")

    # 5. scale_linear
    sc = evaluate_tracker_day(
        _inp(
            name="Focus",
            rule_type="scale_linear",
            cfg={"field_key": "focus", "min": "1", "max": "5"},
            fields=[_spec("focus", "rating", agg="avg")],
            entries=[EntryData({"focus": "4"}, None, "2026-12-23T10:00:00Z")],
        )
    )
    assert sc.score == Decimal("7.50")

    # 6. checklist_ratio (weighted checklist items + multi-entry boolean goals)
    cl_spec = _spec(
        "habits",
        "checklist",
        agg="latest",
        val_json={
            "items": [
                {"id": "h1", "label": "Read", "is_core": True},
                {"id": "h2", "label": "Water", "is_core": False},
            ]
        },
    )
    cl = evaluate_tracker_day(
        _inp(
            name="Habits",
            rule_type="checklist_ratio",
            cfg={"field_key": "habits", "core_weight": "1.50", "standard_weight": "1.00"},
            fields=[cl_spec],
            entries=[
                EntryData(
                    {"habits": [{"id": "h1", "done": True}, {"id": "h2", "done": False}]},
                    None,
                    "2026-12-23T21:00:00Z",
                )
            ],
        )
    )
    assert cl.score == Decimal("6.00")

    goals = evaluate_tracker_day(
        _inp(
            name="Goals",
            rule_type="checklist_ratio",
            cfg={"field_key": "is_done", "priority_field_key": "horizon_priority"},
            fields=[
                _spec("is_done", "boolean", agg="count"),
                _spec("horizon_priority", "select", agg="count"),
            ],
            entries=[
                EntryData(
                    {"is_done": True, "horizon_priority": "daily_high"},
                    None,
                    "2026-12-23T09:00:00Z",
                ),
                EntryData(
                    {"is_done": False, "horizon_priority": "weekly_milestone"},
                    None,
                    "2026-12-23T10:00:00Z",
                ),
            ],
        )
    )
    assert goals.score == Decimal("6.67")  # 2.0 / 3.0 * 10

    # 7. range_tiers on custom 0..5 scale normalized to 0..10
    rt_cfg = validate_scoring_rule(
        "range_tiers",
        {
            "field_key": "screen",
            "scale_min": "0",
            "scale_max": "5",
            "tiers": [
                {
                    "min": "0",
                    "min_inclusive": True,
                    "max": "60",
                    "max_inclusive": True,
                    "rating": "5",
                    "label": "Great",
                },
                {
                    "min": "61",
                    "min_inclusive": True,
                    "max": None,
                    "max_inclusive": True,
                    "rating": "4",
                    "label": "OK",
                },
            ],
        },
        fields=[_spec("screen", "duration", unit="min", agg="sum")],
    )
    rt = evaluate_tracker_day(
        _inp(
            name="Screen",
            rule_type="range_tiers",
            cfg=rt_cfg,
            fields=[_spec("screen", "duration", unit="min", agg="sum")],
            entries=[EntryData({"screen": "90"}, None, "2026-12-23T22:00:00Z")],
        )
    )
    assert rt.score == Decimal("8.00")  # 4/5 normalized to 0..10

    # 8. composite_weighted full & partial
    comp_cfg = validate_scoring_rule(
        "composite_weighted",
        {
            "components": [
                {
                    "field_key": "minutes",
                    "rule_type": "threshold_linear",
                    "weight_pct": "80.00",
                    "target": "240",
                },
                {
                    "field_key": "quality",
                    "rule_type": "scale_linear",
                    "weight_pct": "20.00",
                    "min": "1",
                    "max": "5",
                },
            ],
            "output_quality": True,
        },
        fields=[
            _spec("minutes", "duration", unit="min", agg="sum"),
            _spec("quality", "rating", agg="avg"),
        ],
    )
    comp_partial = evaluate_tracker_day(
        _inp(
            name="Study Comp",
            rule_type="composite_weighted",
            cfg=comp_cfg,
            fields=[
                _spec("minutes", "duration", unit="min", agg="sum"),
                _spec("quality", "rating", agg="avg"),
            ],
            entries=[EntryData({"minutes": "120"}, None, "2026-12-23T11:00:00Z")],
        )
    )
    assert comp_partial.data_status == "partial"
    assert comp_partial.score == Decimal("5.00")

    # rest_exempt & not_scheduled stay None
    exempt = evaluate_tracker_day(
        _inp(
            name="Workout",
            rule_type="binary",
            cfg={"field_key": "achieved", "target_value": True},
            tracking_mode="yes_no",
            fields=[_spec("achieved", "boolean")],
            entries=[],
            is_exempt=True,
        )
    )
    assert exempt.data_status == "rest_exempt" and exempt.score is None

    unsched = evaluate_tracker_day(
        _inp(
            name="Weekend",
            rule_type="binary",
            cfg={"field_key": "achieved", "target_value": True},
            tracking_mode="yes_no",
            fields=[_spec("achieved", "boolean")],
            entries=[],
            is_scheduled=False,
        )
    )
    assert unsched.data_status == "not_scheduled" and unsched.score is None


def test_genuine_zero_vs_insufficient_data_and_secondary_indices() -> None:
    missed = _inp(
        name="Workout",
        rule_type="binary",
        cfg={"field_key": "achieved", "target_value": True},
        tracking_mode="yes_no",
        weight=Decimal("10.00"),
        fields=[_spec("achieved", "boolean")],
        entries=[EntryData({"achieved": False}, False, "2026-12-23T20:00:00Z")],
    )
    unlogged_heavy = _inp(
        name="Study",
        rule_type="threshold_linear",
        cfg={"field_key": "minutes", "target": "240"},
        weight=Decimal("30.00"),
        fields=[_spec("minutes", "duration", agg="sum")],
        entries=[],
    )

    # 25% coverage < 50% threshold -> insufficient data (None), NOT 0.00
    insuff = compute_daily_score(
        record_date=date(2026, 12, 23),
        formula_version="v2.0.0",
        missing_policy="normalize_active",
        min_coverage_pct=Decimal("50.00"),
        include_partial=True,
        tracker_inputs=[missed, unlogged_heavy],
    )
    assert insuff.coverage_pct == Decimal("25.00")
    assert insuff.is_valid_day is False
    assert insuff.total_score is None

    # Same missed entry alone (100% coverage >= 50%) -> genuine 0.00!
    genuine_zero = compute_daily_score(
        record_date=date(2026, 12, 23),
        formula_version="v2.0.0",
        missing_policy="normalize_active",
        min_coverage_pct=Decimal("50.00"),
        include_partial=True,
        tracker_inputs=[missed],
    )
    assert genuine_zero.coverage_pct == Decimal("100.00")
    assert genuine_zero.is_valid_day is True
    assert genuine_zero.total_score == Decimal("0.00")

    # Consistency index requires >= 5 valid days
    assert compute_consistency_index_14d([Decimal("80")] * 4) is None
    c14 = compute_consistency_index_14d([Decimal("80")] * 14)
    assert c14 == Decimal("100.00")


def test_anti_double_counting_and_declarative_validation() -> None:
    fields = [
        _spec("a", "number"),
        _spec("b", "number"),
    ]
    # Duplicate field_key in composite_weighted
    with pytest.raises(AppError) as exc:
        validate_scoring_rule(
            "composite_weighted",
            {
                "components": [
                    {
                        "field_key": "a",
                        "rule_type": "threshold_linear",
                        "weight_pct": "50",
                        "target": "10",
                    },
                    {
                        "field_key": "a",
                        "rule_type": "threshold_linear",
                        "weight_pct": "50",
                        "target": "20",
                    },
                ]
            },
            fields=fields,
        )
    assert exc.value.code == "DUPLICATE_COMPOSITE_FIELD_KEY"

    # Weights not summing to 100%
    with pytest.raises(AppError) as exc:
        validate_scoring_rule(
            "composite_weighted",
            {
                "components": [
                    {
                        "field_key": "a",
                        "rule_type": "threshold_linear",
                        "weight_pct": "40",
                        "target": "10",
                    },
                    {
                        "field_key": "b",
                        "rule_type": "threshold_linear",
                        "weight_pct": "40",
                        "target": "20",
                    },
                ]
            },
            fields=fields,
        )
    assert exc.value.code == "INVALID_COMPOSITE_WEIGHTS"

    # Cross-tracker reference rejected
    with pytest.raises(AppError) as exc:
        validate_scoring_rule(
            "composite_weighted",
            {
                "components": [
                    {
                        "field_key": "a",
                        "tracker_id": str(uuid.uuid4()),
                        "rule_type": "threshold_linear",
                        "weight_pct": "50",
                        "target": "10",
                    },
                    {
                        "field_key": "b",
                        "rule_type": "threshold_linear",
                        "weight_pct": "50",
                        "target": "20",
                    },
                ]
            },
            fields=fields,
        )
    assert exc.value.code == "DOUBLE_COUNTING_DISALLOWED"

    # eval / arbitrary code rejected
    with pytest.raises(AppError):
        validate_scoring_rule("eval_python", {"code": "1+1"}, fields=fields)

    with pytest.raises(AppError):
        validate_custom_formula_rubric({"expression": "eval('1+1')"})

    # yes_no rejects numeric-only rules
    with pytest.raises(AppError) as exc:
        validate_scoring_rule(
            "threshold_linear",
            {"field_key": "achieved", "target": "10"},
            tracking_mode="yes_no",
        )
    assert exc.value.code == "INCOMPATIBLE_SCORING_RULE"


def test_neutral_baseline_partial_excluded_unknown_field_wrap_band_and_int_bands() -> None:
    # 1. include_partial=False under neutral_baseline treats excluded partial as neutral 5.00
    full = _inp(
        name="Study",
        rule_type="threshold_linear",
        cfg={"field_key": "minutes", "target": "100"},
        weight=Decimal("10.00"),
        fields=[_spec("minutes", "duration", agg="sum")],
        entries=[EntryData({"minutes": "100"}, None, "2026-12-23T10:00:00Z")],
        ws_name="Core",
        cat_name="Focus",
    )
    partial_tracker = _inp(
        name="Checkins",
        rule_type="binary",
        cfg={"field_key": "achieved", "target_value": True},
        weight=Decimal("10.00"),
        tracking_mode="yes_no",
        fields=[_spec("achieved", "boolean", agg="count")],
        entries=[
            EntryData({"achieved": True}, True, "2026-12-23T09:00:00Z"),
            EntryData({"achieved": False}, False, "2026-12-23T18:00:00Z"),
        ],
        ws_name="Core",
        cat_name="Focus",
    )
    comp = compute_daily_score(
        record_date=date(2026, 12, 23),
        formula_version="v2.0.0",
        missing_policy="neutral_baseline",
        min_coverage_pct=Decimal("50.00"),
        include_partial=False,
        tracker_inputs=[full, partial_tracker],
    )
    assert comp.coverage_pct == Decimal("50.00")
    assert comp.is_valid_day is True
    # (10 * 10 + 5 * 10) / (10 * 20) * 100 = 75.00 (NOT 50.00!)
    assert comp.total_score == Decimal("75.00")
    assert comp.workspace_summaries[0].score == Decimal("75.00")
    assert comp.category_summaries[0].score == Decimal("75.00")

    # 2. Unknown field_key rejected when fields are supplied (single rule & range_tiers)
    known_fields = [_spec("minutes", "duration", agg="sum")]
    with pytest.raises(AppError) as exc_nf:
        validate_scoring_rule(
            "threshold_linear",
            {"field_key": "nonexistent", "target": "60"},
            fields=known_fields,
        )
    assert exc_nf.value.code == "VALIDATION_ERROR"

    with pytest.raises(AppError) as exc_rt:
        validate_scoring_rule(
            "range_tiers",
            {
                "field_key": "nonexistent",
                "scale_min": "0",
                "scale_max": "10",
                "tiers": [
                    {
                        "min": "0",
                        "min_inclusive": True,
                        "max": None,
                        "max_inclusive": True,
                        "rating": "10",
                        "label": "All",
                    }
                ],
            },
            fields=known_fields,
        )
    assert exc_rt.value.code == "VALIDATION_ERROR"

    # 3. Midnight-wrapping time_of_day target_band without max_deviation
    tod_fields = [_spec("bedtime", "time_of_day", agg="latest")]
    wrap_cfg = validate_scoring_rule(
        "target_band",
        {"field_key": "bedtime", "min_target": "22:45", "max_target": "00:15"},
        fields=tod_fields,
    )
    in_band = evaluate_tracker_day(
        _inp(
            name="Bedtime",
            rule_type="target_band",
            cfg=wrap_cfg,
            fields=tod_fields,
            entries=[EntryData({"bedtime": "23:30"}, None, "2026-12-23T23:30:00Z")],
        )
    )
    assert in_band.score == Decimal("10.00")
    # 01:00 is 45m outside 00:15 with circular band width 90m -> (1 - 45/90) * 10 = 5.00
    outside = evaluate_tracker_day(
        _inp(
            name="Bedtime",
            rule_type="target_band",
            cfg=wrap_cfg,
            fields=tod_fields,
            entries=[EntryData({"bedtime": "01:00"}, None, "2026-12-24T01:00:00Z")],
        )
    )
    assert outside.score == Decimal("5.00")

    # 4. Custom formula rubric score_bands use exact ints, never floats
    rubric = validate_custom_formula_rubric(
        {"score_bands": {"steady": "50", "strong": "70", "elite": "85"}}
    )
    bands = rubric["score_bands"]
    assert type(bands["steady"]) is int and bands["steady"] == 50
    assert type(bands["strong"]) is int and bands["strong"] == 70
    assert type(bands["elite"]) is int and bands["elite"] == 85
