"""Declarative scoring rule and custom formula rubric validator (ARD-05, ARD-09).

Strictly whitelisted declarative rules only — never uses eval(), exec(), or user scripts.
"""

import re
from collections.abc import Mapping, Sequence
from decimal import Decimal
from typing import Any

from fastapi import status

from app.core.errors import AppError
from app.modules.trackers.rating_engine import validate_rating_config
from app.modules.trackers.validator import NUMERIC_FIELD_TYPES, FieldSpec, parse_exact_decimal

SUPPORTED_SCORING_RULES: frozenset[str] = frozenset(
    {
        "binary",
        "threshold_linear",
        "cap_decay",
        "target_band",
        "scale_linear",
        "checklist_ratio",
        "range_tiers",
        "composite_weighted",
    }
)
SINGLE_FIELD_SCORING_RULES: frozenset[str] = SUPPORTED_SCORING_RULES - {"composite_weighted"}
ALLOWED_MISSING_POLICIES: frozenset[str] = frozenset(
    {"normalize_active", "neutral_baseline", "zero_unlogged"}
)
FORMULA_VERSION_RE = re.compile(r"^v\d+\.\d+\.\d+(?:-[a-z0-9]+)?$")
_HHMM_RE = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d$")

MIN_COMPOSITE_COMPONENTS = 2
MAX_COMPOSITE_COMPONENTS = 6


def _parse_hhmm_minutes(raw: Any, field_name: str) -> Decimal:
    if isinstance(raw, str) and _HHMM_RE.match(raw.strip()):
        hh, mm = raw.strip().split(":")
        return Decimal(int(hh) * 60 + int(mm))
    return parse_exact_decimal(raw, field_name)


def _validate_single_rule(
    rule_type: str,
    cfg: Mapping[str, Any],
    *,
    tracking_mode: str,
    field_map: Mapping[str, FieldSpec],
) -> dict[str, Any]:
    if rule_type not in SINGLE_FIELD_SCORING_RULES:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message=f"Unsupported single-field scoring rule '{rule_type}'.",
        )

    if rule_type == "range_tiers":
        fk = str(cfg.get("field_key") or "").strip()
        if not fk:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message="range_tiers scoring rule requires field_key.",
            )
        if field_map and fk not in field_map:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message=f"Field '{fk}' does not exist on this tracker.",
            )
        rt_payload = dict(cfg)
        rt_payload["rule_type"] = "range_tiers"
        return validate_rating_config(
            rt_payload,
            tracking_mode=tracking_mode,
            fields=list(field_map.values()),
        )

    field_key = cfg.get("field_key")
    if tracking_mode == "yes_no" and not field_key:
        field_key = "achieved"
    if not isinstance(field_key, str) or not field_key.strip():
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message=f"Scoring rule '{rule_type}' requires a target field_key.",
        )
    field_key = field_key.strip()
    matched = field_map.get(field_key)
    if field_map and matched is None:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message=f"Field '{field_key}' does not exist on this tracker.",
        )
    field_type = matched.field_type if matched is not None else None

    if matched is not None:
        if rule_type == "binary" and field_type != "boolean":
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="INCOMPATIBLE_SCORING_RULE",
                message="binary scoring rule requires a boolean field.",
            )
        if rule_type in ("threshold_linear", "cap_decay") and field_type not in (
            "number",
            "duration",
            "currency",
        ):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="INCOMPATIBLE_SCORING_RULE",
                message=f"{rule_type} requires a number, duration, or currency field.",
            )
        if rule_type == "target_band" and field_type not in (
            "number",
            "duration",
            "currency",
            "time_of_day",
        ):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="INCOMPATIBLE_SCORING_RULE",
                message="target_band requires a number, duration, currency, or time_of_day field.",
            )
        if rule_type == "scale_linear" and field_type not in NUMERIC_FIELD_TYPES:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="INCOMPATIBLE_SCORING_RULE",
                message="scale_linear requires a rating or numeric field.",
            )
        if rule_type == "checklist_ratio" and field_type not in ("checklist", "boolean"):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="INCOMPATIBLE_SCORING_RULE",
                message="checklist_ratio requires a checklist or boolean field.",
            )

    out: dict[str, Any] = {"field_key": field_key}

    if rule_type == "binary":
        out["target_value"] = bool(cfg.get("target_value", True))
    elif rule_type == "threshold_linear":
        target = parse_exact_decimal(cfg.get("target"), "target")
        if target <= Decimal("0"):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message="threshold_linear target must be greater than 0.",
            )
        out["target"] = str(target)
    elif rule_type == "cap_decay":
        limit = parse_exact_decimal(cfg.get("limit"), "limit")
        hard_cap = parse_exact_decimal(cfg.get("hard_cap"), "hard_cap")
        if limit < Decimal("0"):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message="cap_decay limit must be >= 0.",
            )
        if hard_cap <= limit:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message="cap_decay hard_cap must be greater than limit.",
            )
        out["limit"] = str(limit)
        out["hard_cap"] = str(hard_cap)
    elif rule_type == "target_band":
        if cfg.get("min_target") is not None and cfg.get("max_target") is not None:
            min_t = _parse_hhmm_minutes(cfg["min_target"], "min_target")
            max_t = _parse_hhmm_minutes(cfg["max_target"], "max_target")
            out["min_target"] = (
                str(cfg["min_target"]) if field_type == "time_of_day" else str(min_t)
            )
            out["max_target"] = (
                str(cfg["max_target"]) if field_type == "time_of_day" else str(max_t)
            )
        elif cfg.get("target") is not None and cfg.get("tolerance") is not None:
            target_val = _parse_hhmm_minutes(cfg["target"], "target")
            tol = parse_exact_decimal(cfg["tolerance"], "tolerance")
            if tol < Decimal("0"):
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="VALIDATION_ERROR",
                    message="target_band tolerance must be >= 0.",
                )
            min_t = target_val - tol
            max_t = target_val + tol
            out["target"] = str(cfg["target"])
            out["tolerance"] = str(tol)
            out["min_target"] = str(min_t)
            out["max_target"] = str(max_t)
        else:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message="target_band requires either min_target/max_target or target/tolerance.",
            )
        if min_t > max_t and field_type != "time_of_day":
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message="target_band min_target must be <= max_target.",
            )
        if cfg.get("max_deviation") is not None:
            max_dev = parse_exact_decimal(cfg["max_deviation"], "max_deviation")
            if max_dev <= Decimal("0"):
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="VALIDATION_ERROR",
                    message="target_band max_deviation must be greater than 0.",
                )
            out["max_deviation"] = str(max_dev)
    elif rule_type == "scale_linear":
        min_v = parse_exact_decimal(cfg.get("min", "1"), "min")
        max_v = parse_exact_decimal(cfg.get("max", "5"), "max")
        if min_v >= max_v:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message="scale_linear min must be less than max.",
            )
        out["min"] = str(min_v)
        out["max"] = str(max_v)
    elif rule_type == "checklist_ratio":
        if cfg.get("core_weight") is not None:
            cw = parse_exact_decimal(cfg["core_weight"], "core_weight")
            if cw <= Decimal("0"):
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="VALIDATION_ERROR",
                    message="checklist_ratio core_weight must be > 0.",
                )
            out["core_weight"] = str(cw)
        if cfg.get("standard_weight") is not None:
            sw = parse_exact_decimal(cfg["standard_weight"], "standard_weight")
            if sw <= Decimal("0"):
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="VALIDATION_ERROR",
                    message="checklist_ratio standard_weight must be > 0.",
                )
            out["standard_weight"] = str(sw)
        if cfg.get("priority_field_key") is not None:
            pfk = str(cfg["priority_field_key"]).strip()
            if pfk:
                out["priority_field_key"] = pfk

    return out


def validate_scoring_rule(
    rule_type: str | None,
    config_json: Mapping[str, Any] | None,
    *,
    tracking_mode: str = "manual_input",
    fields: Sequence[FieldSpec] = (),
) -> dict[str, Any]:
    """Validate declarative tracker scoring rule config and return normalized dict."""
    if not rule_type or rule_type not in SUPPORTED_SCORING_RULES:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message=f"Unsupported scoring_rule_type '{rule_type}'.",
        )
    if tracking_mode == "yes_no" and rule_type != "binary":
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="INCOMPATIBLE_SCORING_RULE",
            message=(
                f"Scoring rule '{rule_type}' is incompatible with yes_no trackers. "
                "Only 'binary' is permitted."
            ),
        )
    if config_json is None or not isinstance(config_json, Mapping):
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message="scoring_config_json is required for the selected scoring_rule_type.",
        )

    field_map = {f.field_key: f for f in fields if not f.is_archived}

    if rule_type == "composite_weighted":
        raw_components = config_json.get("components")
        if (
            not isinstance(raw_components, list)
            or len(raw_components) < MIN_COMPOSITE_COMPONENTS
            or len(raw_components) > MAX_COMPOSITE_COMPONENTS
        ):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message=(
                    f"composite_weighted requires between {MIN_COMPOSITE_COMPONENTS} and "
                    f"{MAX_COMPOSITE_COMPONENTS} sub-rule components."
                ),
            )
        seen_fields: set[str] = set()
        total_pct = Decimal("0.00")
        normalized_components: list[dict[str, Any]] = []
        for idx, comp in enumerate(raw_components):
            if not isinstance(comp, Mapping):
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="VALIDATION_ERROR",
                    message=f"Component {idx} must be an object.",
                )
            sub_rule = str(comp.get("rule_type") or "")
            if sub_rule not in SINGLE_FIELD_SCORING_RULES:
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="VALIDATION_ERROR",
                    message=(
                        f"Component {idx} rule_type '{sub_rule}' must be a single-field rule "
                        "(nested composite_weighted is disallowed)."
                    ),
                )
            if "tracker_id" in comp:
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="DOUBLE_COUNTING_DISALLOWED",
                    message="Cross-tracker references inside composite_weighted are disallowed.",
                )
            weight_pct = parse_exact_decimal(
                comp.get("weight_pct"), f"components[{idx}].weight_pct"
            )
            if weight_pct <= Decimal("0"):
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="INVALID_COMPOSITE_WEIGHTS",
                    message=f"Component {idx} weight_pct must be greater than 0.",
                )
            norm_sub = _validate_single_rule(
                sub_rule,
                comp,
                tracking_mode=tracking_mode,
                field_map=field_map,
            )
            sub_fk = str(norm_sub["field_key"])
            if sub_fk in seen_fields:
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="DUPLICATE_COMPOSITE_FIELD_KEY",
                    message=(
                        f"field_key '{sub_fk}' appears more than once in composite_weighted "
                        "(anti-double-counting guardrail)."
                    ),
                )
            seen_fields.add(sub_fk)
            total_pct += weight_pct
            norm_sub["rule_type"] = sub_rule
            norm_sub["weight_pct"] = f"{weight_pct.quantize(Decimal('0.01')):.2f}"
            normalized_components.append(norm_sub)

        if total_pct != Decimal("100.00"):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="INVALID_COMPOSITE_WEIGHTS",
                message=(
                    f"composite_weighted component weights must sum strictly to 100.00% "
                    f"(got {total_pct}%)."
                ),
            )
        out: dict[str, Any] = {"components": normalized_components}
    else:
        out = _validate_single_rule(
            rule_type,
            config_json,
            tracking_mode=tracking_mode,
            field_map=field_map,
        )

    if "output_quality" in config_json:
        out["output_quality"] = bool(config_json["output_quality"])
    return out


def validate_custom_formula_rubric(rubric_json: Mapping[str, Any]) -> dict[str, Any]:
    """Validate declarative custom formula version parameters (zero code/expressions)."""
    allowed_keys = {
        "missing_policy",
        "min_coverage_pct",
        "include_partial",
        "consistency_window_days",
        "consistency_min_valid_days",
        "score_bands",
        "tracker_weight_overrides",
    }
    extra = set(rubric_json.keys()) - allowed_keys
    if extra:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message=f"Unsupported formula rubric key(s): {', '.join(sorted(extra))}.",
        )

    missing_policy = str(rubric_json.get("missing_policy", "normalize_active"))
    if missing_policy not in ALLOWED_MISSING_POLICIES:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message=(
                "missing_policy must be one of "
                "'normalize_active', 'neutral_baseline', or 'zero_unlogged'."
            ),
        )

    min_cov = parse_exact_decimal(rubric_json.get("min_coverage_pct", "50.00"), "min_coverage_pct")
    if min_cov < Decimal("0") or min_cov > Decimal("100"):
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message="min_coverage_pct must be between 0.00 and 100.00.",
        )

    include_partial = bool(rubric_json.get("include_partial", True))

    raw_window = rubric_json.get("consistency_window_days", 14)
    raw_min_days = rubric_json.get("consistency_min_valid_days", 5)
    if (
        isinstance(raw_window, bool)
        or not isinstance(raw_window, int)
        or not (7 <= raw_window <= 30)
    ):
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message="consistency_window_days must be an integer between 7 and 30.",
        )
    if (
        isinstance(raw_min_days, bool)
        or not isinstance(raw_min_days, int)
        or not (1 <= raw_min_days <= raw_window)
    ):
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message=f"consistency_min_valid_days must be between 1 and {raw_window}.",
        )

    raw_bands = rubric_json.get("score_bands", {"elite": 85, "strong": 70, "steady": 50})
    if not isinstance(raw_bands, Mapping):
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message="score_bands must be an object with elite, strong, and steady thresholds.",
        )
    steady = parse_exact_decimal(raw_bands.get("steady", 50), "score_bands.steady")
    strong = parse_exact_decimal(raw_bands.get("strong", 70), "score_bands.strong")
    elite = parse_exact_decimal(raw_bands.get("elite", 85), "score_bands.elite")
    if not (Decimal("0") < steady < strong < elite <= Decimal("100")):
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message="score_bands must satisfy 0 < steady < strong < elite <= 100.",
        )

    normalized_overrides: dict[str, str] = {}
    raw_overrides = rubric_json.get("tracker_weight_overrides")
    if raw_overrides is not None:
        if not isinstance(raw_overrides, Mapping):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message="tracker_weight_overrides must be an object mapping tracker_id to weight.",
            )
        for tid_k, w_val in raw_overrides.items():
            dec_w = parse_exact_decimal(w_val, f"tracker_weight_overrides.{tid_k}")
            if dec_w < Decimal("0") or dec_w > Decimal("9999.99"):
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="VALIDATION_ERROR",
                    message=f"Weight override for {tid_k} must be between 0 and 9999.99.",
                )
            normalized_overrides[str(tid_k)] = f"{dec_w.quantize(Decimal('0.01')):.2f}"

    return {
        "engine": "v2_configurable",
        "scale_max": 100,
        "tracker_max": 10,
        "default_missing_policy": missing_policy,
        "default_min_coverage_pct": f"{min_cov.quantize(Decimal('0.01')):.2f}",
        "include_partial": include_partial,
        "consistency_window_days": raw_window,
        "consistency_min_valid_days": raw_min_days,
        "supported_rules": sorted(SUPPORTED_SCORING_RULES),
        "score_bands": {
            "elite": int(elite) if elite == int(elite) else str(elite),
            "strong": int(strong) if strong == int(strong) else str(strong),
            "steady": int(steady) if steady == int(steady) else str(steady),
        },
        "tracker_weight_overrides": normalized_overrides,
    }
