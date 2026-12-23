"""Tests for per-tracker configurable Rating Engine & range_tiers (ARD-09, ARD-15)."""

from decimal import Decimal

import pytest

from app.core.errors import AppError
from app.modules.trackers.rating_engine import evaluate_rating, validate_rating_config
from app.modules.trackers.validator import FieldSpec


def _screen_time_config() -> dict[str, object]:
    return {
        "rule_type": "range_tiers",
        "field_key": "screen_time_minutes",
        "scale_min": "0",
        "scale_max": "10",
        "gap_policy": "reject",
        "tiers": [
            {
                "min": "0",
                "min_inclusive": True,
                "max": "60",
                "max_inclusive": True,
                "rating": "10",
                "label": "Excellent",
                "status_kind": "complete",
            },
            {
                "min": "61",
                "min_inclusive": True,
                "max": "120",
                "max_inclusive": True,
                "rating": "8",
                "label": "Controlled",
                "status_kind": "complete",
            },
            {
                "min": "121",
                "min_inclusive": True,
                "max": "180",
                "max_inclusive": True,
                "rating": "6",
                "label": "Moderate",
                "status_kind": "partial",
            },
            {
                "min": "181",
                "min_inclusive": True,
                "max": "240",
                "max_inclusive": True,
                "rating": "3",
                "label": "High",
                "status_kind": "partial",
            },
            {
                "min": "240",
                "min_inclusive": False,
                "max": None,
                "max_inclusive": True,
                "rating": "0",
                "label": "Excessive",
                "status_kind": "missed",
            },
        ],
    }


def test_screen_time_range_tiers_worked_example_and_explanation() -> None:
    spec = FieldSpec("screen_time_minutes", "Screen Time", "duration", "min", True, True, "sum", {})
    norm = validate_rating_config(_screen_time_config(), fields=[spec])
    res = evaluate_rating(norm, input_value=95, unit="min")
    assert res.computed_rating == Decimal("8.00")
    assert res.rating_scale_max == Decimal("10.00")
    assert res.explanation["status"] == "evaluated"
    assert res.explanation["matched_tier"]["label"] == "Controlled"
    assert res.explanation["normalized_10"] == "8.00"
    assert "95 min" in res.explanation["summary"]
    assert "8.00/10.00" in res.explanation["summary"]

    # Boundary > 240 -> 0
    assert evaluate_rating(norm, input_value=241, unit="min").computed_rating == Decimal("0.00")
    # Missing / unlogged / exempt -> NULL (never 0)
    assert evaluate_rating(norm, input_value=None, entry_count=0).computed_rating is None
    assert evaluate_rating(norm, input_value=95, is_exempt=True).computed_rating is None
    assert evaluate_rating(norm, input_value=None, entry_count=1).computed_rating is None


def test_custom_scales_normalize_to_10_and_overlap_gap_rejected() -> None:
    cfg_5 = {
        "rule_type": "range_tiers",
        "field_key": "hours",
        "scale_min": "0",
        "scale_max": "5",
        "tiers": [
            {"min": "0", "max": "2", "max_inclusive": False, "rating": "1", "label": "Low"},
            {"min": "2", "min_inclusive": True, "max": None, "rating": "4", "label": "Good"},
        ],
    }
    norm = validate_rating_config(cfg_5)
    res = evaluate_rating(norm, input_value="3")
    assert res.computed_rating == Decimal("4.00")
    assert res.explanation["normalized_10"] == "8.00"

    # Overlapping boundary -> RATING_RULE_OVERLAP
    with pytest.raises(AppError) as ov:
        validate_rating_config(
            {
                "rule_type": "range_tiers",
                "field_key": "x",
                "tiers": [
                    {"min": "0", "max": "60", "max_inclusive": True, "rating": "10", "label": "A"},
                    {"min": "60", "min_inclusive": True, "max": "120", "rating": "5", "label": "B"},
                ],
            }
        )
    assert ov.value.code == "RATING_RULE_OVERLAP"

    # Gap on non-integer-step field -> RATING_RULE_GAP
    with pytest.raises(AppError) as gp:
        validate_rating_config(
            {
                "rule_type": "range_tiers",
                "field_key": "spend",
                "tiers": [
                    {
                        "min": "0",
                        "max": "100",
                        "max_inclusive": True,
                        "rating": "10",
                        "label": "Low",
                    },
                    {
                        "min": "150",
                        "min_inclusive": True,
                        "max": None,
                        "rating": "0",
                        "label": "High",
                    },
                ],
            }
        )
    assert gp.value.code == "RATING_RULE_GAP"


def test_yes_no_rating_compatibility_and_proportional_mixed_day() -> None:
    with pytest.raises(AppError) as exc:
        validate_rating_config(_screen_time_config(), tracking_mode="yes_no")
    assert exc.value.code == "INCOMPATIBLE_RATING_RULE"

    binary_cfg = validate_rating_config(
        {"rule_type": "binary", "scale_min": "0", "scale_max": "10"},
        tracking_mode="yes_no",
    )
    mixed = evaluate_rating(binary_cfg, input_value=True, entry_count=3, achieved_count=2)
    assert mixed.computed_rating == Decimal("6.67")
    assert "2 of 3 achieved" in mixed.explanation["summary"]
