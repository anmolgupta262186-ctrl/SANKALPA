"""Declarative target evaluator for universal tracking modes (ARD-15 Clarification).

Supports:
- `manual_input` with optional non-forcing `reference_target` (`auto_evaluate_status: false`).
- `yes_no` with:
  - `simple_binary` (`target_config_json = None` or `{"kind": "simple_binary", ...}`)
  - `threshold_condition` (`{"kind": "threshold_condition", "operator", "target_value", "unit"}`)
Zero eval() or exec(). Exact Decimal comparisons only.

Storage split invariant:
- `values_json` stores `achieved`, `evaluation_source`, and optional `observed_value`.
- `primary_boolean_value` stores the canonical evaluated outcome.
- `target_snapshot_json` freezes ONLY target configuration & evaluation metadata
  (never `observed_value`).
"""

from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from fastapi import status

from app.core.errors import AppError
from app.modules.trackers.validator import MAX_UNIT_LENGTH, parse_exact_decimal

ALLOWED_TRACKING_MODES: frozenset[str] = frozenset({"manual_input", "yes_no"})
ALLOWED_OPERATORS: frozenset[str] = frozenset({"lt", "lte", "gt", "gte", "eq", "neq"})
MAX_CONDITION_LABEL_LENGTH = 160


@dataclass(frozen=True)
class YesNoEvaluation:
    achieved: bool
    evaluation_source: str  # 'direct_answer' | 'observed_value'
    observed_value_str: str | None
    snapshot: dict[str, Any]


def _normalize_condition_label(raw: Any) -> str | None:
    if raw is None:
        return None
    if not isinstance(raw, str):
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="INVALID_TARGET_CONFIG",
            message="condition_label must be a string.",
        )
    cleaned = raw.strip()
    if len(cleaned) > MAX_CONDITION_LABEL_LENGTH:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="INVALID_TARGET_CONFIG",
            message=f"condition_label must be at most {MAX_CONDITION_LABEL_LENGTH} characters.",
        )
    return cleaned or None


def validate_target_config(
    tracking_mode: str,
    target_config_json: Mapping[str, Any] | None,
) -> dict[str, Any] | None:
    """Validate and normalize trackers.target_config_json (zero eval)."""
    if tracking_mode not in ALLOWED_TRACKING_MODES:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message="tracking_mode must be 'manual_input' or 'yes_no'.",
        )

    if tracking_mode == "yes_no":
        if target_config_json is None:
            return None
        kind = target_config_json.get("kind", "simple_binary")
        if kind == "simple_binary":
            forbidden = {"operator", "target_value", "unit"} & set(target_config_json.keys())
            if forbidden:
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="INVALID_TARGET_CONFIG",
                    message=(
                        "simple_binary target_config_json must not define operator, "
                        "target_value, or unit."
                    ),
                )
            out: dict[str, Any] = {"kind": "simple_binary"}
            label = _normalize_condition_label(target_config_json.get("condition_label"))
            if label is not None:
                out["condition_label"] = label
            return out

        if kind == "threshold_condition":
            operator = target_config_json.get("operator")
            if not isinstance(operator, str) or operator not in ALLOWED_OPERATORS:
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="INVALID_TARGET_CONFIG",
                    message="threshold_condition requires operator in lt, lte, gt, gte, eq, neq.",
                )
            if (
                "target_value" not in target_config_json
                or target_config_json["target_value"] is None
            ):
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="INVALID_TARGET_CONFIG",
                    message="threshold_condition requires a numeric target_value.",
                )
            target_dec = parse_exact_decimal(target_config_json["target_value"], "target_value")
            raw_unit = target_config_json.get("unit")
            if not isinstance(raw_unit, str) or not raw_unit.strip():
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="INVALID_TARGET_CONFIG",
                    message="threshold_condition requires a non-empty unit.",
                )
            unit = raw_unit.strip()
            if len(unit) > MAX_UNIT_LENGTH:
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="INVALID_TARGET_CONFIG",
                    message=f"unit must be at most {MAX_UNIT_LENGTH} characters.",
                )
            out = {
                "kind": "threshold_condition",
                "operator": operator,
                "target_value": str(target_dec),
                "unit": unit,
            }
            label = _normalize_condition_label(target_config_json.get("condition_label"))
            if label is not None:
                out["condition_label"] = label
            return out

        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="INVALID_TARGET_CONFIG",
            message=(
                "yes_no target_config_json.kind must be 'simple_binary' or 'threshold_condition'."
            ),
        )

    # manual_input
    if target_config_json is None:
        return None
    kind = target_config_json.get("kind")
    if kind != "reference_target":
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="INVALID_TARGET_CONFIG",
            message="manual_input target_config_json.kind must be 'reference_target'.",
        )
    if target_config_json.get("auto_evaluate_status", False) is not False:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="INVALID_TARGET_CONFIG",
            message="manual_input reference_target must keep auto_evaluate_status set to false.",
        )
    ref_out: dict[str, Any] = {
        "kind": "reference_target",
        "auto_evaluate_status": False,
    }
    if "operator" in target_config_json and target_config_json["operator"] is not None:
        op = target_config_json["operator"]
        if not isinstance(op, str) or op not in ALLOWED_OPERATORS:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="INVALID_TARGET_CONFIG",
                message="Invalid operator in reference_target.",
            )
        ref_out["operator"] = op
    if "target_value" in target_config_json and target_config_json["target_value"] is not None:
        ref_out["target_value"] = str(
            parse_exact_decimal(target_config_json["target_value"], "target_value")
        )
    if "unit" in target_config_json and target_config_json["unit"] is not None:
        u = str(target_config_json["unit"]).strip()
        if len(u) > MAX_UNIT_LENGTH:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="INVALID_TARGET_CONFIG",
                message=f"unit must be at most {MAX_UNIT_LENGTH} characters.",
            )
        if u:
            ref_out["unit"] = u
    label = _normalize_condition_label(target_config_json.get("condition_label"))
    if label is not None:
        ref_out["condition_label"] = label
    return ref_out


def build_frozen_target_snapshot(
    tracking_mode: str,
    target_config_json: Mapping[str, Any] | None,
) -> dict[str, Any]:
    """Freeze ONLY target config & metadata (never observed_value)."""
    if tracking_mode == "yes_no":
        if (
            target_config_json is None
            or target_config_json.get("kind", "simple_binary") == "simple_binary"
        ):
            snap: dict[str, Any] = {
                "tracking_mode": "yes_no",
                "kind": "simple_binary",
            }
            if target_config_json and target_config_json.get("condition_label"):
                snap["condition_label"] = str(target_config_json["condition_label"])
            return snap
        snap = {
            "tracking_mode": "yes_no",
            "kind": "threshold_condition",
            "operator": str(target_config_json["operator"]),
            "target_value": str(target_config_json["target_value"]),
            "unit": str(target_config_json["unit"]),
        }
        if target_config_json.get("condition_label"):
            snap["condition_label"] = str(target_config_json["condition_label"])
        return snap

    if target_config_json is None:
        return {"tracking_mode": "manual_input", "kind": "none"}
    snap = {"tracking_mode": "manual_input", **dict(target_config_json)}
    return snap


def compare_decimal(observed: Decimal, operator: str, target: Decimal) -> bool:
    """Declarative exact Decimal comparison (zero eval)."""
    if operator == "lt":
        return observed < target
    if operator == "lte":
        return observed <= target
    if operator == "gt":
        return observed > target
    if operator == "gte":
        return observed >= target
    if operator == "eq":
        return observed == target
    if operator == "neq":
        return observed != target
    raise AppError(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        code="INVALID_TARGET_CONFIG",
        message=f"Unsupported operator '{operator}'.",
    )


def evaluate_yes_no_input(
    raw_values: Mapping[str, Any],
    snapshot: Mapping[str, Any],
) -> YesNoEvaluation:
    """Evaluate a yes_no entry strictly against its active or frozen snapshot.

    Enforces single-authoritative-outcome XOR rule:
    - `simple_binary`: accepts `achieved: bool` only; rejects `observed_value` (422).
    - `threshold_condition`: accepts EITHER `achieved: bool` XOR `observed_value: DecimalStr`;
      sending both returns `422 AMBIGUOUS_TARGET_INPUT`.
    """
    kind = str(snapshot.get("kind", "simple_binary"))
    has_achieved = "achieved" in raw_values and raw_values["achieved"] is not None
    has_observed = "observed_value" in raw_values and raw_values["observed_value"] is not None

    if kind == "simple_binary":
        if has_observed:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="OBSERVED_VALUE_UNSUPPORTED",
                message="observed_value is not supported on simple_binary yes_no trackers.",
            )
        if not has_achieved:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message="yes_no entry requires boolean 'achieved'.",
            )
        if not isinstance(raw_values["achieved"], bool):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message="Field 'achieved' must be a boolean.",
            )
        return YesNoEvaluation(
            achieved=raw_values["achieved"],
            evaluation_source="direct_answer",
            observed_value_str=None,
            snapshot=dict(snapshot),
        )

    # threshold_condition
    if has_achieved and has_observed:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="AMBIGUOUS_TARGET_INPUT",
            message=(
                "Provide either 'achieved' (direct yes/no) OR 'observed_value' "
                "(measured value), not both."
            ),
        )
    if not has_achieved and not has_observed:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message="Provide either 'achieved' or 'observed_value' for threshold_condition entry.",
        )
    if has_achieved:
        if not isinstance(raw_values["achieved"], bool):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message="Field 'achieved' must be a boolean.",
            )
        return YesNoEvaluation(
            achieved=raw_values["achieved"],
            evaluation_source="direct_answer",
            observed_value_str=None,
            snapshot=dict(snapshot),
        )

    observed_dec = parse_exact_decimal(raw_values["observed_value"], "observed_value")
    target_dec = Decimal(str(snapshot["target_value"]))
    operator = str(snapshot["operator"])
    achieved = compare_decimal(observed_dec, operator, target_dec)
    return YesNoEvaluation(
        achieved=achieved,
        evaluation_source="observed_value",
        observed_value_str=str(observed_dec),
        snapshot=dict(snapshot),
    )
