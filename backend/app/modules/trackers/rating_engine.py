"""Declarative per-tracker configurable rating engine (ARD-09, ARD-15).

Supports `range_tiers` (8th whitelisted declarative rule) plus 6 single-field rules:
`binary`, `threshold_linear`, `cap_decay`, `target_band`, `scale_linear`, `checklist_ratio`.
Runs strictly on exact Python Decimal (zero float drift, zero eval/exec).
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from fastapi import status

from app.core.errors import AppError
from app.modules.trackers.validator import NUMERIC_FIELD_TYPES, FieldSpec, parse_exact_decimal

SUPPORTED_RATING_RULES: frozenset[str] = frozenset(
    {
        "binary",
        "threshold_linear",
        "cap_decay",
        "target_band",
        "scale_linear",
        "checklist_ratio",
        "range_tiers",
    }
)
INTEGER_STEP_FIELD_TYPES: frozenset[str] = frozenset({"duration", "rating"})
MAX_RANGE_TIERS = 20


@dataclass(frozen=True)
class RatingResult:
    computed_rating: Decimal | None
    rating_scale_max: Decimal | None
    explanation: dict[str, Any]


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _clamp(val: Decimal, low: Decimal, high: Decimal) -> Decimal:
    if val < low:
        return low
    if val > high:
        return high
    return val


def _normalize_to_10(rating: Decimal, scale_min: Decimal, scale_max: Decimal) -> Decimal:
    return _q2(((rating - scale_min) / (scale_max - scale_min)) * Decimal("10"))


def _parse_scale(cfg: Mapping[str, Any]) -> tuple[Decimal, Decimal]:
    scale_min = parse_exact_decimal(cfg.get("scale_min", "0"), "scale_min")
    scale_max = parse_exact_decimal(cfg.get("scale_max", "10"), "scale_max")
    if scale_min < Decimal("0") or scale_max > Decimal("1000") or scale_min >= scale_max:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message="Rating scale must satisfy 0 <= scale_min < scale_max <= 1000.",
        )
    return scale_min, scale_max


def _validate_range_tiers(
    cfg: Mapping[str, Any],
    *,
    scale_min: Decimal,
    scale_max: Decimal,
    field_type: str | None,
) -> list[dict[str, Any]]:
    raw_tiers = cfg.get("tiers")
    if not isinstance(raw_tiers, list) or len(raw_tiers) == 0:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message="range_tiers requires a non-empty 'tiers' list.",
        )
    if len(raw_tiers) > MAX_RANGE_TIERS:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message=f"range_tiers supports at most {MAX_RANGE_TIERS} tiers.",
        )

    parsed: list[dict[str, Any]] = []
    lower_unbounded_count = 0
    upper_unbounded_count = 0

    for idx, t in enumerate(raw_tiers):
        if not isinstance(t, Mapping):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message=f"Tier {idx} must be an object.",
            )
        t_min = (
            parse_exact_decimal(t["min"], f"tiers[{idx}].min") if t.get("min") is not None else None
        )
        t_max = (
            parse_exact_decimal(t["max"], f"tiers[{idx}].max") if t.get("max") is not None else None
        )
        min_inc = bool(t.get("min_inclusive", True))
        max_inc = bool(t.get("max_inclusive", True))
        if t_min is None:
            lower_unbounded_count += 1
        if t_max is None:
            upper_unbounded_count += 1
        if (
            t_min is not None
            and t_max is not None
            and (t_min > t_max or (t_min == t_max and not (min_inc and max_inc)))
        ):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message=f"Tier {idx} has inverted or empty bounds.",
            )
        if "rating" not in t or t["rating"] is None:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message=f"Tier {idx} requires a rating value.",
            )
        rating = parse_exact_decimal(t["rating"], f"tiers[{idx}].rating")
        if rating < scale_min or rating > scale_max:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message=f"Tier {idx} rating must be within [{scale_min}, {scale_max}].",
            )
        label = str(t.get("label", "")).strip()
        if not label or len(label) > 60:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message=f"Tier {idx} label must be 1..60 characters.",
            )
        status_kind = t.get("status_kind")
        if status_kind is not None and status_kind not in (
            "complete",
            "partial",
            "missed",
            "neutral",
        ):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message=f"Tier {idx} status_kind is invalid.",
            )
        parsed.append(
            {
                "min": t_min,
                "min_inclusive": min_inc,
                "max": t_max,
                "max_inclusive": max_inc,
                "rating": rating,
                "label": label,
                "status_kind": status_kind,
            }
        )

    if lower_unbounded_count > 1 or upper_unbounded_count > 1:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="RATING_RULE_OVERLAP",
            message="Multiple unbounded lower or upper range tiers are contradictory.",
        )

    # Sort deterministically by lower bound (-infinity first)
    def _sort_key(item: dict[str, Any]) -> tuple[int, Decimal, int]:
        if item["min"] is None:
            return (0, Decimal(0), 0)
        return (1, item["min"], 0 if item["min_inclusive"] else 1)

    parsed.sort(key=_sort_key)

    gap_policy = str(cfg.get("gap_policy", "reject"))
    is_int_step = field_type in INTEGER_STEP_FIELD_TYPES

    for i in range(len(parsed) - 1):
        curr = parsed[i]
        nxt = parsed[i + 1]
        if curr["max"] is None or nxt["min"] is None:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="RATING_RULE_OVERLAP",
                message="Unbounded tier overlaps with an adjacent tier.",
            )
        c_max: Decimal = curr["max"]
        n_min: Decimal = nxt["min"]
        if c_max > n_min:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="RATING_RULE_OVERLAP",
                message=f"Range tier '{curr['label']}' overlaps '{nxt['label']}'.",
            )
        if c_max == n_min:
            if curr["max_inclusive"] and nxt["min_inclusive"]:
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="RATING_RULE_OVERLAP",
                    message=(
                        f"Range tiers '{curr['label']}' and '{nxt['label']}' both include "
                        f"boundary {c_max}."
                    ),
                )
            if gap_policy == "reject" and not curr["max_inclusive"] and not nxt["min_inclusive"]:
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="RATING_RULE_GAP",
                    message=f"Gap detected at exact boundary {c_max}.",
                )
        else:
            # c_max < n_min
            if gap_policy == "reject":
                int_contiguous = (
                    is_int_step
                    and curr["max_inclusive"]
                    and nxt["min_inclusive"]
                    and c_max == c_max.to_integral_value()
                    and n_min == n_min.to_integral_value()
                    and (n_min - c_max) == Decimal("1")
                )
                if not int_contiguous:
                    raise AppError(
                        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                        code="RATING_RULE_GAP",
                        message=(
                            f"Gap detected between '{curr['label']}' ({c_max}) "
                            f"and '{nxt['label']}' ({n_min})."
                        ),
                    )

    return [
        {
            "min": str(t["min"]) if t["min"] is not None else None,
            "min_inclusive": t["min_inclusive"],
            "max": str(t["max"]) if t["max"] is not None else None,
            "max_inclusive": t["max_inclusive"],
            "rating": str(t["rating"]),
            "label": t["label"],
            **({"status_kind": t["status_kind"]} if t["status_kind"] is not None else {}),
        }
        for t in parsed
    ]


def validate_rating_config(
    rating_config_json: Mapping[str, Any],
    *,
    tracking_mode: str = "manual_input",
    fields: Sequence[FieldSpec] = (),
) -> dict[str, Any]:
    """Validate declarative rating_config_json and return normalized dict."""
    rule_type = rating_config_json.get("rule_type")
    if not isinstance(rule_type, str) or rule_type not in SUPPORTED_RATING_RULES:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message=f"Unsupported rating rule_type '{rule_type}'.",
        )

    if tracking_mode == "yes_no" and rule_type != "binary":
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="INCOMPATIBLE_RATING_RULE",
            message=(
                f"Rating rule '{rule_type}' is incompatible with yes_no trackers. "
                "Only 'binary' is permitted."
            ),
        )

    scale_min, scale_max = _parse_scale(rating_config_json)
    field_key = rating_config_json.get("field_key")
    if tracking_mode == "yes_no" and not field_key:
        field_key = "achieved"
    if not isinstance(field_key, str) or not field_key.strip():
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message="rating_config_json requires a target field_key.",
        )
    field_key = field_key.strip()
    field_map = {f.field_key: f for f in fields if not f.is_archived}
    matched_field = field_map.get(field_key)
    field_type = matched_field.field_type if matched_field else None

    if matched_field is not None:
        if rule_type == "range_tiers" and field_type not in NUMERIC_FIELD_TYPES:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="INCOMPATIBLE_RATING_RULE",
                message="range_tiers requires a number, duration, currency, or rating field.",
            )
        if rule_type == "binary" and field_type != "boolean":
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="INCOMPATIBLE_RATING_RULE",
                message="binary rating rule requires a boolean field.",
            )
        if rule_type == "checklist_ratio" and field_type != "checklist":
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="INCOMPATIBLE_RATING_RULE",
                message="checklist_ratio rating rule requires a checklist field.",
            )
        if (
            rule_type in ("threshold_linear", "cap_decay", "target_band", "scale_linear")
            and field_type not in NUMERIC_FIELD_TYPES
        ):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="INCOMPATIBLE_RATING_RULE",
                message=f"{rule_type} requires a numeric/duration/currency/rating field.",
            )

    out: dict[str, Any] = {
        "rule_type": rule_type,
        "field_key": field_key,
        "scale_min": str(scale_min),
        "scale_max": str(scale_max),
    }

    if rule_type == "range_tiers":
        gap_policy = str(rating_config_json.get("gap_policy", "reject"))
        if gap_policy not in ("reject", "allow"):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message="gap_policy must be 'reject' or 'allow'.",
            )
        out["gap_policy"] = gap_policy
        out["tiers"] = _validate_range_tiers(
            rating_config_json,
            scale_min=scale_min,
            scale_max=scale_max,
            field_type=field_type,
        )
    elif rule_type == "binary":
        out["target_value"] = bool(rating_config_json.get("target_value", True))
    elif rule_type == "threshold_linear":
        target = parse_exact_decimal(rating_config_json.get("target"), "target")
        if target <= Decimal("0"):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message="threshold_linear target must be > 0.",
            )
        out["target"] = str(target)
    elif rule_type == "cap_decay":
        limit = parse_exact_decimal(rating_config_json.get("limit"), "limit")
        hard_cap = parse_exact_decimal(rating_config_json.get("hard_cap"), "hard_cap")
        if hard_cap <= limit:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message="cap_decay hard_cap must be > limit.",
            )
        out["limit"] = str(limit)
        out["hard_cap"] = str(hard_cap)
    elif rule_type == "target_band":
        min_t = parse_exact_decimal(rating_config_json.get("min_target"), "min_target")
        max_t = parse_exact_decimal(rating_config_json.get("max_target"), "max_target")
        if min_t > max_t:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message="target_band min_target must be <= max_target.",
            )
        out["min_target"] = str(min_t)
        out["max_target"] = str(max_t)
        if rating_config_json.get("max_deviation") is not None:
            dev = parse_exact_decimal(rating_config_json["max_deviation"], "max_deviation")
            if dev <= Decimal("0"):
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="VALIDATION_ERROR",
                    message="max_deviation must be > 0.",
                )
            out["max_deviation"] = str(dev)
    elif rule_type == "scale_linear":
        min_v = parse_exact_decimal(rating_config_json.get("min", "1"), "min")
        max_v = parse_exact_decimal(rating_config_json.get("max", "5"), "max")
        if min_v >= max_v:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message="scale_linear min must be < max.",
            )
        out["min"] = str(min_v)
        out["max"] = str(max_v)

    return out


def _matches_tier(value: Decimal, tier: Mapping[str, Any]) -> bool:
    t_min = Decimal(str(tier["min"])) if tier.get("min") is not None else None
    t_max = Decimal(str(tier["max"])) if tier.get("max") is not None else None
    min_inc = bool(tier.get("min_inclusive", True))
    max_inc = bool(tier.get("max_inclusive", True))
    if t_min is not None:
        if min_inc and value < t_min:
            return False
        if not min_inc and value <= t_min:
            return False
    if t_max is not None:
        if max_inc and value > t_max:
            return False
        if not max_inc and value >= t_max:
            return False
    return True


def _format_tier_range(tier: Mapping[str, Any], unit: str | None) -> str:
    unit_suffix = f" {unit}" if unit else ""
    t_min = tier.get("min")
    t_max = tier.get("max")
    if t_min is None and t_max is not None:
        op = "<=" if tier.get("max_inclusive", True) else "<"
        return f"{op} {t_max}{unit_suffix}"
    if t_min is not None and t_max is None:
        op = ">=" if tier.get("min_inclusive", True) else ">"
        return f"{op} {t_min}{unit_suffix}"
    return f"{t_min}–{t_max}{unit_suffix}"


def _null_rating(
    status_reason: str, rule_type: str, field_key: str, scale_min: Decimal, scale_max: Decimal
) -> RatingResult:
    return RatingResult(
        computed_rating=None,
        rating_scale_max=scale_max,
        explanation={
            "status": status_reason,
            "rule_type": rule_type,
            "field_key": field_key,
            "input_value": None,
            "unit": None,
            "matched_tier": None,
            "rating": None,
            "scale_min": f"{_q2(scale_min):.2f}",
            "scale_max": f"{_q2(scale_max):.2f}",
            "normalized_10": None,
            "summary": f"No rating computed ({status_reason.replace('_', ' ')}).",
        },
    )


def evaluate_rating(
    rating_config_json: Mapping[str, Any],
    *,
    input_value: Any,
    unit: str | None = None,
    entry_count: int = 1,
    is_exempt: bool = False,
    achieved_count: int | None = None,
) -> RatingResult:
    """Evaluate a validated rating_config_json against an input value."""
    rule_type = str(rating_config_json["rule_type"])
    field_key = str(rating_config_json["field_key"])
    scale_min, scale_max = _parse_scale(rating_config_json)
    span = scale_max - scale_min

    if is_exempt:
        return _null_rating("exempt", rule_type, field_key, scale_min, scale_max)
    if entry_count == 0:
        return _null_rating("unlogged", rule_type, field_key, scale_min, scale_max)

    # Conflicting multi_entry yes_no deterministic proportional rating (ARD-09 + ARD-15)
    if rule_type == "binary" and achieved_count is not None and entry_count > 1:
        rating = _q2(scale_min + (Decimal(achieved_count) / Decimal(entry_count)) * span)
        norm = _normalize_to_10(rating, scale_min, scale_max)
        return RatingResult(
            computed_rating=rating,
            rating_scale_max=_q2(scale_max),
            explanation={
                "status": "evaluated",
                "rule_type": "binary",
                "field_key": field_key,
                "input_value": f"{achieved_count}/{entry_count}",
                "unit": None,
                "matched_tier": None,
                "rating": f"{rating:.2f}",
                "scale_min": f"{_q2(scale_min):.2f}",
                "scale_max": f"{_q2(scale_max):.2f}",
                "normalized_10": f"{norm:.2f}",
                "summary": (
                    f"{achieved_count} of {entry_count} achieved -> "
                    f"{rating:.2f}/{_q2(scale_max):.0f}"
                ),
            },
        )

    if input_value is None:
        return _null_rating("missing_field", rule_type, field_key, scale_min, scale_max)

    matched_tier_info: dict[str, Any] | None = None
    summary = ""

    if rule_type == "range_tiers":
        val = parse_exact_decimal(input_value, field_key)
        matched = next(
            (t for t in rating_config_json.get("tiers", []) if _matches_tier(val, t)), None
        )
        if matched is None:
            return _null_rating("unmatched_range", rule_type, field_key, scale_min, scale_max)
        rating = _q2(Decimal(str(matched["rating"])))
        matched_tier_info = {
            "min": matched.get("min"),
            "min_inclusive": bool(matched.get("min_inclusive", True)),
            "max": matched.get("max"),
            "max_inclusive": bool(matched.get("max_inclusive", True)),
            "label": str(matched["label"]),
        }
        unit_str = f" {unit}" if unit else ""
        range_str = _format_tier_range(matched, unit)
        summary = (
            f"{val}{unit_str} matched {range_str} ({matched['label']}) -> "
            f"{rating:.2f}/{_q2(scale_max):.2f}"
        )
        raw_input_str = str(val)
    elif rule_type == "binary":
        if not isinstance(input_value, bool):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message="binary rating preview expects a boolean value.",
            )
        target_bool = bool(rating_config_json.get("target_value", True))
        rating = _q2(scale_max if input_value == target_bool else scale_min)
        raw_input_str = "true" if input_value else "false"
        outcome_word = "Matched" if input_value == target_bool else "Missed"
        summary = f"{outcome_word} target -> {rating:.2f}/{_q2(scale_max):.2f}"
    elif rule_type == "threshold_linear":
        val = parse_exact_decimal(input_value, field_key)
        target = Decimal(str(rating_config_json["target"]))
        ratio = _clamp(val / target, Decimal("0"), Decimal("1"))
        rating = _q2(scale_min + ratio * span)
        raw_input_str = str(val)
        summary = f"{val} / {target} -> {rating:.2f}/{_q2(scale_max):.2f}"
    elif rule_type == "cap_decay":
        val = parse_exact_decimal(input_value, field_key)
        limit = Decimal(str(rating_config_json["limit"]))
        hard_cap = Decimal(str(rating_config_json["hard_cap"]))
        if val <= limit:
            ratio = Decimal("1")
        elif val >= hard_cap:
            ratio = Decimal("0")
        else:
            ratio = (hard_cap - val) / (hard_cap - limit)
        rating = _q2(scale_min + _clamp(ratio, Decimal("0"), Decimal("1")) * span)
        raw_input_str = str(val)
        summary = f"{val} (limit {limit}, cap {hard_cap}) -> {rating:.2f}/{_q2(scale_max):.2f}"
    elif rule_type == "target_band":
        val = parse_exact_decimal(input_value, field_key)
        min_t = Decimal(str(rating_config_json["min_target"]))
        max_t = Decimal(str(rating_config_json["max_target"]))
        if min_t <= val <= max_t:
            ratio = Decimal("1")
        else:
            dev_raw = rating_config_json.get("max_deviation")
            max_dev = (
                Decimal(str(dev_raw)) if dev_raw is not None else max(Decimal("1"), (max_t - min_t))
            )
            dist = (min_t - val) if val < min_t else (val - max_t)
            ratio = _clamp(Decimal("1") - (dist / max_dev), Decimal("0"), Decimal("1"))
        rating = _q2(scale_min + ratio * span)
        raw_input_str = str(val)
        summary = f"{val} vs band [{min_t}, {max_t}] -> {rating:.2f}/{_q2(scale_max):.2f}"
    elif rule_type == "scale_linear":
        val = parse_exact_decimal(input_value, field_key)
        min_v = Decimal(str(rating_config_json["min"]))
        max_v = Decimal(str(rating_config_json["max"]))
        ratio = _clamp((val - min_v) / (max_v - min_v), Decimal("0"), Decimal("1"))
        rating = _q2(scale_min + ratio * span)
        raw_input_str = str(val)
        summary = f"{val} on [{min_v}, {max_v}] -> {rating:.2f}/{_q2(scale_max):.2f}"
    elif rule_type == "checklist_ratio":
        if isinstance(input_value, list):
            if not input_value:
                return _null_rating("missing_field", rule_type, field_key, scale_min, scale_max)
            done = sum(1 for x in input_value if isinstance(x, Mapping) and x.get("done") is True)
            ratio = Decimal(done) / Decimal(len(input_value))
            raw_input_str = f"{done}/{len(input_value)}"
        else:
            ratio = _clamp(parse_exact_decimal(input_value, field_key), Decimal("0"), Decimal("1"))
            raw_input_str = str(ratio)
        rating = _q2(scale_min + ratio * span)
        summary = f"Checklist ratio {raw_input_str} -> {rating:.2f}/{_q2(scale_max):.2f}"
    else:
        return _null_rating("unsupported_rule", rule_type, field_key, scale_min, scale_max)

    norm = _normalize_to_10(rating, scale_min, scale_max)
    return RatingResult(
        computed_rating=_q2(rating),
        rating_scale_max=_q2(scale_max),
        explanation={
            "status": "evaluated",
            "rule_type": rule_type,
            "field_key": field_key,
            "input_value": raw_input_str,
            "unit": unit,
            "matched_tier": matched_tier_info,
            "rating": f"{rating:.2f}",
            "scale_min": f"{_q2(scale_min):.2f}",
            "scale_max": f"{_q2(scale_max):.2f}",
            "normalized_10": f"{norm:.2f}",
            "summary": summary,
        },
    )
