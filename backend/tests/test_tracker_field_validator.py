"""Tests for dynamic 10-type field validator, exact Decimal, and hard caps (ARD-02, ARD-15)."""

import pytest

from app.core.errors import AppError
from app.modules.trackers.validator import (
    FieldSpec,
    validate_entry_values,
    validate_field_definition,
)


def _all_10_specs() -> list[FieldSpec]:
    return [
        FieldSpec("done", "Done", "boolean", None, True, False, "count", {}),
        FieldSpec(
            "weight",
            "Weight",
            "number",
            "kg",
            False,
            False,
            "latest",
            {"min": "0", "max": "300", "decimals": 2},
        ),
        FieldSpec(
            "minutes",
            "Minutes",
            "duration",
            "min",
            False,
            True,
            "sum",
            {"min_minutes": 0, "max_minutes": 1440},
        ),
        FieldSpec("score", "Score", "rating", None, False, False, "avg", {"min": 1, "max": 5}),
        FieldSpec(
            "tasks",
            "Tasks",
            "checklist",
            None,
            False,
            False,
            "latest",
            {"items": [{"id": "a", "label": "A"}, {"id": "b", "label": "B"}]},
        ),
        FieldSpec(
            "note",
            "Note",
            "text",
            None,
            False,
            False,
            "latest",
            {"min_length": 0, "max_length": 4000},
        ),
        FieldSpec(
            "kind",
            "Kind",
            "select",
            None,
            False,
            False,
            "count",
            {"options": [{"key": "deep", "label": "Deep"}, {"key": "light", "label": "Light"}]},
        ),
        FieldSpec(
            "tags",
            "Tags",
            "multi_select",
            None,
            False,
            False,
            "count",
            {
                "options": [{"key": "dsa", "label": "DSA"}, {"key": "sys", "label": "Systems"}],
                "min_items": 0,
                "max_items": 2,
            },
        ),
        FieldSpec(
            "cost",
            "Cost",
            "currency",
            "INR",
            False,
            False,
            "sum",
            {"currency_code": "INR", "min": "0", "decimals": 2},
        ),
        FieldSpec("bedtime", "Bedtime", "time_of_day", None, False, False, "latest", {}),
    ]


def test_all_10_field_types_validate_and_normalize_exact_decimal() -> None:
    specs = _all_10_specs()
    out = validate_entry_values(
        specs,
        {
            "done": True,
            "weight": "72.5",
            "minutes": 95,
            "score": 4,
            "tasks": [{"id": "a", "done": True}, {"id": "b", "done": False}],
            "note": "Solid focus block",
            "kind": "deep",
            "tags": ["dsa", "sys"],
            "cost": "340.1",
            "bedtime": "23:30",
        },
    )
    assert out["weight"] == "72.50"
    assert out["cost"] == "340.10"
    assert out["done"] is True
    assert out["minutes"] == 95
    assert out["bedtime"] == "23:30"


def test_rejects_float_regex_unknown_key_and_invalid_boundaries() -> None:
    specs = _all_10_specs()
    # Reject float drift on number/currency
    with pytest.raises(AppError, match="float"):
        validate_entry_values(specs, {"done": True, "cost": 12.34})
    # Reject int for boolean
    with pytest.raises(AppError, match="boolean"):
        validate_entry_values(specs, {"done": 1})
    # Reject unknown key
    with pytest.raises(AppError) as exc:
        validate_entry_values(specs, {"done": True, "mystery": "x"})
    assert exc.value.code == "UNKNOWN_FIELD_KEY"
    # Reject bad time_of_day
    with pytest.raises(AppError, match="HH:MM"):
        validate_entry_values(specs, {"done": True, "bedtime": "25:99"})
    # Reject oversized text (> 4000)
    with pytest.raises(AppError):
        validate_entry_values(specs, {"done": True, "note": "x" * 4001})
    # Reject > 32 KiB payload
    with pytest.raises(AppError) as size_exc:
        validate_entry_values(specs, {"done": True, "note": "x" * 35000})
    assert size_exc.value.code == "PAYLOAD_TOO_LARGE"
    # Reject user regex in validation_json
    with pytest.raises(AppError, match="regex"):
        validate_field_definition(
            field_key="bad",
            field_type="text",
            unit=None,
            aggregation_mode="latest",
            validation_json={"pattern": "^(a+)+$"},
            tracking_mode="manual_input",
        )
    # Reject 31st option and 51st checklist item
    with pytest.raises(AppError, match="30"):
        validate_field_definition(
            field_key="sel",
            field_type="select",
            unit=None,
            aggregation_mode="count",
            validation_json={"options": [{"key": f"k{i}", "label": f"L{i}"} for i in range(31)]},
            tracking_mode="manual_input",
        )
    with pytest.raises(AppError, match="50"):
        validate_field_definition(
            field_key="chk",
            field_type="checklist",
            unit=None,
            aggregation_mode="latest",
            validation_json={"items": [{"id": f"i{i}", "label": f"L{i}"} for i in range(51)]},
            tracking_mode="manual_input",
        )
    # Reject reserved field keys on yes_no trackers
    for key in ("achieved", "observed_value", "evaluation_source"):
        with pytest.raises(AppError) as r_exc:
            validate_field_definition(
                field_key=key,
                field_type="number",
                unit=None,
                aggregation_mode="sum",
                validation_json={},
                tracking_mode="yes_no",
            )
        assert r_exc.value.code == "RESERVED_FIELD_KEY"
    # Reject incompatible aggregation mode
    with pytest.raises(AppError) as a_exc:
        validate_field_definition(
            field_key="topic",
            field_type="text",
            unit=None,
            aggregation_mode="sum",
            validation_json={},
            tracking_mode="manual_input",
        )
    assert a_exc.value.code == "INCOMPATIBLE_AGGREGATION_MODE"


def test_patch_preserves_archived_and_legacy_values_read_only() -> None:
    specs = [
        FieldSpec("old_field", "Old", "text", None, False, False, "latest", {}, is_archived=True),
        FieldSpec(
            "category",
            "Category",
            "select",
            None,
            False,
            False,
            "count",
            {"options": [{"key": "current", "label": "Current"}]},
        ),
    ]
    patched = validate_entry_values(
        specs,
        {"category": "removed_legacy_key"},
        existing_values={"old_field": "kept", "category": "removed_legacy_key"},
        is_patch=True,
    )
    assert patched["old_field"] == "kept"
    assert patched["category"] == "removed_legacy_key"
