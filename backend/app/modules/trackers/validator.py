"""Dynamic runtime validator for all 10 ARD-02 field types and hard platform caps.

Zero eval(), exec(), or user-supplied regex execution. Uses exact Python Decimal
for `number` and `currency` values, serialized as canonical decimal strings.
"""

import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any

from fastapi import status

from app.core.errors import AppError

MAX_ACTIVE_FIELDS_PER_TRACKER = 20
MAX_CHECKLIST_ITEMS = 50
MAX_OPTIONS_PER_SELECT = 30
MAX_TEXT_LENGTH = 4000
MAX_NOTES_LENGTH = 4000
MAX_VALUES_JSON_BYTES = 32 * 1024
MAX_UNIT_LENGTH = 20

FIELD_KEY_RE = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
OPTION_KEY_RE = re.compile(r"^[a-z0-9][a-z0-9_\-]{0,63}$")
ISO_CURRENCY_RE = re.compile(r"^[A-Z]{3}$")
HHMM_RE = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d$")

ALLOWED_FIELD_TYPES: frozenset[str] = frozenset(
    {
        "boolean",
        "number",
        "duration",
        "rating",
        "checklist",
        "text",
        "select",
        "multi_select",
        "currency",
        "time_of_day",
    }
)
NUMERIC_FIELD_TYPES: frozenset[str] = frozenset({"number", "duration", "currency", "rating"})
ALLOWED_AGGREGATION_MODES: frozenset[str] = frozenset(
    {"sum", "avg", "latest", "max", "min", "count"}
)
NUMERIC_AGGREGATION_MODES: frozenset[str] = frozenset({"sum", "avg", "min", "max"})
YES_NO_RESERVED_FIELD_KEYS: frozenset[str] = frozenset(
    {"achieved", "observed_value", "evaluation_source"}
)


@dataclass(frozen=True)
class FieldSpec:
    """Immutable view of a TrackerField row used by validator & engines."""

    field_key: str
    label: str
    field_type: str
    unit: str | None
    is_required: bool
    is_primary_metric: bool
    aggregation_mode: str
    validation_json: dict[str, Any]
    is_archived: bool = False


def parse_exact_decimal(raw: Any, field_label: str) -> Decimal:
    """Parse an exact finite Decimal without allowing float drift or NaN/Inf."""
    if isinstance(raw, bool):
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message=f"{field_label} must be a valid decimal number.",
        )
    if isinstance(raw, Decimal):
        val = raw
    elif isinstance(raw, int):
        val = Decimal(raw)
    elif isinstance(raw, str):
        stripped = raw.strip()
        if not stripped:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message=f"{field_label} must be a valid decimal number.",
            )
        try:
            val = Decimal(stripped)
        except InvalidOperation as exc:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message=f"{field_label} must be a valid decimal number.",
            ) from exc
    elif isinstance(raw, float):
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message=f"{field_label} must be sent as a decimal string or integer (not float).",
        )
    else:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message=f"{field_label} must be a valid decimal number.",
        )
    if not val.is_finite():
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message=f"{field_label} must be finite.",
        )
    return val


def format_decimal(val: Decimal, decimals: int) -> str:
    if decimals <= 0:
        return str(val.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    quant = Decimal("1").scaleb(-decimals)
    return f"{val.quantize(quant, rounding=ROUND_HALF_UP):f}"


def validate_field_key(
    field_key: str, *, tracking_mode: str, is_system_achieved: bool = False
) -> None:
    if not FIELD_KEY_RE.match(field_key):
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message=(
                "field_key must start with a lowercase letter and use snake_case (<= 64 chars)."
            ),
        )
    if (
        tracking_mode == "yes_no"
        and field_key in YES_NO_RESERVED_FIELD_KEYS
        and not is_system_achieved
    ):
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="RESERVED_FIELD_KEY",
            message=(
                f"field_key '{field_key}' is reserved on yes_no trackers "
                "(achieved, observed_value, evaluation_source)."
            ),
        )


def validate_aggregation_compatibility(field_type: str, aggregation_mode: str) -> None:
    if aggregation_mode not in ALLOWED_AGGREGATION_MODES:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message=f"Unsupported aggregation_mode '{aggregation_mode}'.",
        )
    if field_type not in NUMERIC_FIELD_TYPES and aggregation_mode in NUMERIC_AGGREGATION_MODES:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="INCOMPATIBLE_AGGREGATION_MODE",
            message=(
                f"Aggregation mode '{aggregation_mode}' is not valid for field type "
                f"'{field_type}'. Use 'count' or 'latest'."
            ),
        )


def validate_unit_and_currency(
    field_type: str,
    unit: str | None,
    validation_json: Mapping[str, Any],
) -> tuple[str | None, dict[str, Any]]:
    normalized = dict(validation_json)
    if unit is not None:
        cleaned = unit.strip()
        if len(cleaned) > MAX_UNIT_LENGTH:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message=f"unit must be at most {MAX_UNIT_LENGTH} characters.",
            )
        unit = cleaned or None

    if field_type == "currency":
        raw_code = normalized.get("currency_code")
        code = (
            str(raw_code).strip().upper()
            if raw_code is not None
            else (unit.upper() if unit else "")
        )
        if not ISO_CURRENCY_RE.match(code):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message="currency fields require a valid 3-letter ISO 4217 currency_code.",
            )
        if unit is not None and unit.upper() != code:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message="currency field unit must match validation_json.currency_code.",
            )
        normalized["currency_code"] = code
        unit = code
    return unit, normalized


def validate_field_definition(
    *,
    field_key: str,
    field_type: str,
    unit: str | None,
    aggregation_mode: str,
    validation_json: Mapping[str, Any] | None,
    tracking_mode: str,
    is_system_achieved: bool = False,
) -> tuple[str | None, dict[str, Any]]:
    """Validate a TrackerField definition and return normalized (unit, validation_json)."""
    validate_field_key(
        field_key, tracking_mode=tracking_mode, is_system_achieved=is_system_achieved
    )
    if field_type not in ALLOWED_FIELD_TYPES:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message=f"Unsupported field_type '{field_type}'.",
        )
    validate_aggregation_compatibility(field_type, aggregation_mode)
    raw_val = dict(validation_json) if validation_json is not None else {}
    if "pattern" in raw_val or "regex" in raw_val:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message="User-supplied regex patterns are not permitted.",
        )

    unit, cfg = validate_unit_and_currency(field_type, unit, raw_val)

    if field_type in ("number", "currency"):
        decimals = cfg.get("decimals", 2 if field_type == "currency" else 2)
        if not isinstance(decimals, int) or isinstance(decimals, bool) or not (0 <= decimals <= 4):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message="decimals must be an integer between 0 and 4.",
            )
        cfg["decimals"] = decimals
        min_val = (
            parse_exact_decimal(cfg["min"], "min")
            if "min" in cfg and cfg["min"] is not None
            else None
        )
        max_val = (
            parse_exact_decimal(cfg["max"], "max")
            if "max" in cfg and cfg["max"] is not None
            else None
        )
        if field_type == "currency" and min_val is None:
            min_val = Decimal("0")
        if min_val is not None and max_val is not None and min_val > max_val:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message="validation_json.min must be <= max.",
            )
        if min_val is not None:
            cfg["min"] = str(min_val)
        if max_val is not None:
            cfg["max"] = str(max_val)

    elif field_type == "duration":
        min_m = cfg.get("min_minutes", 0)
        max_m = cfg.get("max_minutes", 1440)
        if (
            not isinstance(min_m, int)
            or isinstance(min_m, bool)
            or not isinstance(max_m, int)
            or isinstance(max_m, bool)
            or min_m < 0
            or max_m > 1440
            or min_m > max_m
        ):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message="duration bounds must satisfy 0 <= min_minutes <= max_minutes <= 1440.",
            )
        cfg["min_minutes"] = min_m
        cfg["max_minutes"] = max_m

    elif field_type == "rating":
        min_r = cfg.get("min", 1)
        max_r = cfg.get("max", 5)
        if (
            not isinstance(min_r, int)
            or isinstance(min_r, bool)
            or not isinstance(max_r, int)
            or isinstance(max_r, bool)
            or min_r < 0
            or max_r > 10
            or min_r >= max_r
        ):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message="rating bounds must satisfy 0 <= min < max <= 10.",
            )
        cfg["min"] = min_r
        cfg["max"] = max_r

    elif field_type == "text":
        min_len = cfg.get("min_length", 0)
        max_len = cfg.get("max_length", MAX_TEXT_LENGTH)
        if (
            not isinstance(min_len, int)
            or isinstance(min_len, bool)
            or not isinstance(max_len, int)
            or isinstance(max_len, bool)
            or min_len < 0
            or max_len > MAX_TEXT_LENGTH
            or min_len > max_len
        ):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message=(
                    f"text bounds must satisfy 0 <= min_length <= max_length <= {MAX_TEXT_LENGTH}."
                ),
            )
        cfg["min_length"] = min_len
        cfg["max_length"] = max_len

    elif field_type in ("select", "multi_select"):
        options = cfg.get("options")
        if not isinstance(options, list) or len(options) == 0:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message=f"{field_type} requires a non-empty options list.",
            )
        if len(options) > MAX_OPTIONS_PER_SELECT:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message=f"{field_type} supports at most {MAX_OPTIONS_PER_SELECT} options.",
            )
        seen: set[str] = set()
        normalized_opts: list[dict[str, str]] = []
        for opt in options:
            if not isinstance(opt, Mapping) or "key" not in opt or "label" not in opt:
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="VALIDATION_ERROR",
                    message="Each option must have 'key' and 'label'.",
                )
            key = str(opt["key"]).strip().lower()
            label = str(opt["label"]).strip()
            if not OPTION_KEY_RE.match(key) or not label or len(label) > 80:
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="VALIDATION_ERROR",
                    message="Option key must be slug-like and label must be 1..80 chars.",
                )
            if key in seen:
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="VALIDATION_ERROR",
                    message=f"Duplicate option key '{key}'.",
                )
            seen.add(key)
            normalized_opts.append({"key": key, "label": label})
        cfg["options"] = normalized_opts
        if field_type == "multi_select":
            min_items = cfg.get("min_items", 0)
            max_items = cfg.get("max_items", len(normalized_opts))
            if (
                not isinstance(min_items, int)
                or isinstance(min_items, bool)
                or not isinstance(max_items, int)
                or isinstance(max_items, bool)
                or min_items < 0
                or max_items > len(normalized_opts)
                or min_items > max_items
            ):
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="VALIDATION_ERROR",
                    message="multi_select min_items/max_items bounds are invalid.",
                )
            cfg["min_items"] = min_items
            cfg["max_items"] = max_items

    elif field_type == "checklist":
        items = cfg.get("items")
        if not isinstance(items, list) or len(items) == 0:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message="checklist requires a non-empty items list.",
            )
        if len(items) > MAX_CHECKLIST_ITEMS:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message=f"checklist supports at most {MAX_CHECKLIST_ITEMS} items.",
            )
        seen_ids: set[str] = set()
        normalized_items: list[dict[str, Any]] = []
        for item in items:
            if not isinstance(item, Mapping) or "id" not in item or "label" not in item:
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="VALIDATION_ERROR",
                    message="Each checklist item must have 'id' and 'label'.",
                )
            item_id = str(item["id"]).strip()
            label = str(item["label"]).strip()
            if not item_id or len(item_id) > 64 or not label or len(label) > 120:
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="VALIDATION_ERROR",
                    message="Checklist item id (1..64) and label (1..120) are required.",
                )
            if item_id in seen_ids:
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="VALIDATION_ERROR",
                    message=f"Duplicate checklist item id '{item_id}'.",
                )
            seen_ids.add(item_id)
            normalized_item: dict[str, Any] = {"id": item_id, "label": label}
            if "is_core" in item:
                normalized_item["is_core"] = bool(item["is_core"])
            normalized_items.append(normalized_item)
        cfg["items"] = normalized_items

    return unit, cfg


def _validate_single_field_value(spec: FieldSpec, raw: Any) -> Any:
    ftype = spec.field_type
    cfg = spec.validation_json
    label = spec.field_key

    if ftype == "boolean":
        if not isinstance(raw, bool):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message=f"Field '{label}' must be a boolean (true or false).",
            )
        return raw

    if ftype in ("number", "currency"):
        val = parse_exact_decimal(raw, label)
        decimals = int(cfg.get("decimals", 2))
        if "min" in cfg and cfg["min"] is not None:
            min_v = Decimal(str(cfg["min"]))
            if val < min_v:
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="VALIDATION_ERROR",
                    message=f"Field '{label}' must be >= {min_v}.",
                )
        elif ftype == "currency" and val < Decimal("0"):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message=f"Field '{label}' must be >= 0.",
            )
        if "max" in cfg and cfg["max"] is not None:
            max_v = Decimal(str(cfg["max"]))
            if val > max_v:
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="VALIDATION_ERROR",
                    message=f"Field '{label}' must be <= {max_v}.",
                )
        return format_decimal(val, decimals)

    if ftype == "duration":
        if not isinstance(raw, int) or isinstance(raw, bool):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message=f"Field '{label}' must be an integer number of minutes.",
            )
        min_m = int(cfg.get("min_minutes", 0))
        max_m = int(cfg.get("max_minutes", 1440))
        if not (min_m <= raw <= max_m):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message=f"Field '{label}' must be between {min_m} and {max_m} minutes.",
            )
        return raw

    if ftype == "rating":
        if not isinstance(raw, int) or isinstance(raw, bool):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message=f"Field '{label}' must be an integer rating.",
            )
        min_r = int(cfg.get("min", 1))
        max_r = int(cfg.get("max", 5))
        if not (min_r <= raw <= max_r):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message=f"Field '{label}' must be between {min_r} and {max_r}.",
            )
        return raw

    if ftype == "text":
        if not isinstance(raw, str):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message=f"Field '{label}' must be a string.",
            )
        min_len = int(cfg.get("min_length", 0))
        max_len = min(int(cfg.get("max_length", MAX_TEXT_LENGTH)), MAX_TEXT_LENGTH)
        if len(raw) < min_len or len(raw) > max_len:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message=f"Field '{label}' length must be between {min_len} and {max_len}.",
            )
        return raw

    if ftype == "time_of_day":
        if not isinstance(raw, str) or not HHMM_RE.match(raw):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message=f"Field '{label}' must use 24-hour HH:MM format.",
            )
        return raw

    if ftype == "select":
        if not isinstance(raw, str):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message=f"Field '{label}' must be an option key string.",
            )
        valid_keys = {str(o["key"]) for o in cfg.get("options", [])}
        if raw not in valid_keys:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message=f"Field '{label}' received an unknown option key.",
            )
        return raw

    if ftype == "multi_select":
        if not isinstance(raw, list):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message=f"Field '{label}' must be a list of option keys.",
            )
        valid_keys = {str(o["key"]) for o in cfg.get("options", [])}
        seen_keys: set[str] = set()
        out: list[str] = []
        for item in raw:
            if not isinstance(item, str) or item not in valid_keys:
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="VALIDATION_ERROR",
                    message=f"Field '{label}' contains an invalid option key.",
                )
            if item in seen_keys:
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="VALIDATION_ERROR",
                    message=f"Field '{label}' contains duplicate option keys.",
                )
            seen_keys.add(item)
            out.append(item)
        min_items = int(cfg.get("min_items", 0))
        max_items = int(cfg.get("max_items", len(valid_keys)))
        if len(out) < min_items or len(out) > max_items:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message=f"Field '{label}' requires between {min_items} and {max_items} items.",
            )
        return out

    if ftype == "checklist":
        if not isinstance(raw, list):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message=f"Field '{label}' must be a list of checklist states.",
            )
        declared_ids = {str(i["id"]) for i in cfg.get("items", [])}
        seen_ids: set[str] = set()
        normalized: list[dict[str, Any]] = []
        for entry in raw:
            if (
                not isinstance(entry, Mapping)
                or "id" not in entry
                or "done" not in entry
                or not isinstance(entry["done"], bool)
            ):
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="VALIDATION_ERROR",
                    message=f"Each item in '{label}' must have 'id' and boolean 'done'.",
                )
            item_id = str(entry["id"])
            if item_id not in declared_ids:
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="VALIDATION_ERROR",
                    message=f"Field '{label}' contains an unknown checklist item id.",
                )
            if item_id in seen_ids:
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="VALIDATION_ERROR",
                    message=f"Field '{label}' contains duplicate checklist item ids.",
                )
            seen_ids.add(item_id)
            normalized.append({"id": item_id, "done": entry["done"]})
        return normalized

    raise AppError(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        code="VALIDATION_ERROR",
        message=f"Unsupported field type '{ftype}'.",
    )


def enforce_payload_size_cap(values_json: Mapping[str, Any]) -> None:
    encoded = json.dumps(values_json, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    if len(encoded) > MAX_VALUES_JSON_BYTES:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="PAYLOAD_TOO_LARGE",
            message=f"values_json exceeds the {MAX_VALUES_JSON_BYTES}-byte limit.",
        )


def validate_entry_values(
    fields: Sequence[FieldSpec],
    raw_values: Mapping[str, Any],
    *,
    existing_values: Mapping[str, Any] | None = None,
    allowed_extra_keys: frozenset[str] = frozenset(),
    skip_required_keys: frozenset[str] = frozenset(),
    is_patch: bool = False,
) -> dict[str, Any]:
    """Validate an entry payload against active TrackerField specs.

    On PATCH (`existing_values` provided):
    - Previously stored archived field keys are retained read-only without error.
    - Untouched legacy values (e.g., removed select option keys) are preserved read-only.
    - Newly introduced unknown keys are strictly rejected with `422 UNKNOWN_FIELD_KEY`.
    """
    enforce_payload_size_cap(raw_values)
    active_by_key = {f.field_key: f for f in fields if not f.is_archived}
    archived_keys = {f.field_key for f in fields if f.is_archived}
    existing = dict(existing_values) if existing_values is not None else {}

    normalized: dict[str, Any] = {}

    if is_patch:
        for k, v in existing.items():
            if k in archived_keys or k in allowed_extra_keys:
                normalized[k] = v

    for key, val in raw_values.items():
        if key in allowed_extra_keys:
            normalized[key] = val
            continue
        if key in archived_keys:
            if is_patch and key in existing and val == existing[key]:
                normalized[key] = existing[key]
                continue
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="UNKNOWN_FIELD_KEY",
                message=f"Field '{key}' is archived and cannot accept new values.",
            )
        spec = active_by_key.get(key)
        if spec is None:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="UNKNOWN_FIELD_KEY",
                message=f"Unknown field key '{key}'.",
            )
        if val is None:
            if spec.is_required and key not in skip_required_keys:
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="VALIDATION_ERROR",
                    message=f"Required field '{key}' cannot be null.",
                )
            normalized[key] = None
            continue
        # On partial PATCH, allow untouched legacy value even if option/bound evolved forward-only.
        if is_patch and key in existing and val == existing[key]:
            normalized[key] = val
            continue
        normalized[key] = _validate_single_field_value(spec, val)

    # On PATCH, carry forward untouched active fields from existing row.
    if is_patch:
        for key in active_by_key:
            if key not in normalized and key in existing:
                normalized[key] = existing[key]
    else:
        for key, spec in active_by_key.items():
            if (
                spec.is_required
                and key not in skip_required_keys
                and (key not in normalized or normalized[key] is None)
            ):
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="VALIDATION_ERROR",
                    message=f"Required field '{key}' is missing.",
                )

    enforce_payload_size_cap(normalized)
    return normalized


def extract_primary_values(
    fields: Sequence[FieldSpec],
    values_json: Mapping[str, Any],
) -> tuple[Decimal | None, bool | None, Decimal | None]:
    """Compute (primary_numeric_value, primary_boolean_value, completion_ratio)."""
    primary = next((f for f in fields if not f.is_archived and f.is_primary_metric), None)
    if primary is None:
        return None, None, None
    val = values_json.get(primary.field_key)
    if val is None:
        return None, None, None
    if primary.field_type == "boolean":
        b = bool(val)
        return None, b, (Decimal("1.0000") if b else Decimal("0.0000"))
    if primary.field_type in NUMERIC_FIELD_TYPES:
        return Decimal(str(val)), None, None
    if primary.field_type == "checklist" and isinstance(val, list) and val:
        done = sum(1 for item in val if isinstance(item, Mapping) and item.get("done") is True)
        ratio = (Decimal(done) / Decimal(len(val))).quantize(
            Decimal("0.0001"), rounding=ROUND_HALF_UP
        )
        return None, None, ratio
    return None, None, None
