"""Reusable domain-agnostic Decimal aggregation engine (ARD-15, Q10-Q12).

Zero floating-point arithmetic for currency or numeric aggregation.
All calculations use exact Python Decimal rounded with ROUND_HALF_UP.
"""

from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from fastapi import status

from app.core.errors import AppError
from app.modules.trackers.validator import (
    ALLOWED_AGGREGATION_MODES,
    NUMERIC_AGGREGATION_MODES,
    NUMERIC_FIELD_TYPES,
    FieldSpec,
)

MAX_AGGREGATION_WINDOW_DAYS = 400
ALLOWED_PERIODS: frozenset[str] = frozenset({"daily", "weekly", "monthly", "custom"})


@dataclass(frozen=True)
class EntryRecord:
    """Immutable entry view for aggregation and daily summary rollups."""

    record_date: date
    values_json: Mapping[str, Any]
    primary_boolean_value: bool | None = None
    occurred_at_sort: str = ""


def _quant_str(val: Decimal, places: int = 4) -> str:
    quant = Decimal("1").scaleb(-places)
    return f"{val.quantize(quant, rounding=ROUND_HALF_UP):f}"


def _fmt_metric(val: Decimal, field_type: str, decimals: int = 2) -> str:
    if field_type == "currency":
        return f"{val.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP):f}"
    if field_type == "duration":
        if val == val.to_integral_value():
            return str(int(val))
        return f"{val.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP):f}"
    quant = Decimal("1").scaleb(-max(0, min(4, decimals)))
    return f"{val.quantize(quant, rounding=ROUND_HALF_UP):f}"


def _extract_decimals(entries: Sequence[EntryRecord], field_key: str) -> list[Decimal]:
    out: list[Decimal] = []
    for entry in entries:
        raw = entry.values_json.get(field_key)
        if raw is None or isinstance(raw, bool):
            continue
        out.append(Decimal(str(raw)))
    return out


def _compute_single_field_stats(
    entries: Sequence[EntryRecord],
    spec: FieldSpec,
    *,
    mode_override: str | None = None,
) -> dict[str, Any]:
    mode = mode_override or spec.aggregation_mode
    if mode not in ALLOWED_AGGREGATION_MODES:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message=f"Unsupported aggregation '{mode}'.",
        )
    if spec.field_type not in NUMERIC_FIELD_TYPES and mode in NUMERIC_AGGREGATION_MODES:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="INCOMPATIBLE_AGGREGATION_MODE",
            message=(
                f"Aggregation '{mode}' is incompatible with field '{spec.field_key}' "
                f"(type '{spec.field_type}'). Use 'count' or 'latest'."
            ),
        )

    decimals = int(spec.validation_json.get("decimals", 2))
    present_values = [
        e.values_json.get(spec.field_key)
        for e in entries
        if spec.field_key in e.values_json and e.values_json.get(spec.field_key) is not None
    ]
    count = len(present_values)
    latest_val = present_values[-1] if present_values else None

    if spec.field_type in NUMERIC_FIELD_TYPES:
        decs = _extract_decimals(entries, spec.field_key)
        if not decs:
            return {
                "field_key": spec.field_key,
                "field_type": spec.field_type,
                "mode": mode,
                "unit_snapshot": spec.unit,
                "has_entries": False,
                "count": 0,
                "value": None,
                "sum": None,
                "avg": None,
                "min": None,
                "max": None,
                "latest": None,
            }
        total = sum(decs, Decimal("0"))
        avg = total / Decimal(len(decs))
        mn = min(decs)
        mx = max(decs)
        latest_dec = decs[-1]
        sum_s = _fmt_metric(total, spec.field_type, decimals)
        avg_s = _fmt_metric(avg, spec.field_type, decimals if spec.field_type != "duration" else 2)
        min_s = _fmt_metric(mn, spec.field_type, decimals)
        max_s = _fmt_metric(mx, spec.field_type, decimals)
        latest_s = _fmt_metric(latest_dec, spec.field_type, decimals)
        mode_map: dict[str, Any] = {
            "sum": sum_s,
            "avg": avg_s,
            "min": min_s,
            "max": max_s,
            "count": len(decs),
            "latest": latest_s,
        }
        return {
            "field_key": spec.field_key,
            "field_type": spec.field_type,
            "mode": mode,
            "unit_snapshot": spec.unit,
            "has_entries": True,
            "count": len(decs),
            "value": mode_map[mode],
            "sum": sum_s,
            "avg": avg_s,
            "min": min_s,
            "max": max_s,
            "latest": latest_s,
        }

    # Non-numeric fields (count/latest only)
    stats: dict[str, Any] = {
        "field_key": spec.field_key,
        "field_type": spec.field_type,
        "mode": mode,
        "unit_snapshot": spec.unit,
        "has_entries": count > 0,
        "count": count,
        "value": count if mode == "count" else latest_val,
        "sum": None,
        "avg": None,
        "min": None,
        "max": None,
        "latest": latest_val,
    }
    if spec.field_type == "boolean":
        bools = [bool(v) for v in present_values]
        achieved_count = sum(1 for b in bools if b)
        not_achieved_count = count - achieved_count
        rate = _quant_str(Decimal(achieved_count) / Decimal(count), 4) if count > 0 else None
        stats["achieved_count"] = achieved_count
        stats["not_achieved_count"] = not_achieved_count
        stats["achievement_rate"] = rate
    return stats


def compute_day_field_aggregates(
    entries: Sequence[EntryRecord],
    fields: Sequence[FieldSpec],
    *,
    tracking_mode: str = "manual_input",
) -> tuple[dict[str, Any], Decimal | None]:
    """Compute per-field daily stats (`field_aggregates_json`) and primary aggregated_value."""
    if not entries:
        return {}, None

    active_fields = [f for f in fields if not f.is_archived]
    aggregates: dict[str, Any] = {}
    primary_value: Decimal | None = None

    for spec in active_fields:
        stat = _compute_single_field_stats(entries, spec)
        aggregates[spec.field_key] = stat
        if (
            spec.is_primary_metric
            and spec.field_type in NUMERIC_FIELD_TYPES
            and stat["value"] is not None
        ):
            primary_value = Decimal(str(stat["value"]))

    if tracking_mode == "yes_no" and "achieved" not in aggregates:
        outcomes = [e.primary_boolean_value for e in entries if e.primary_boolean_value is not None]
        if outcomes:
            cnt = len(outcomes)
            ach = sum(1 for b in outcomes if b)
            aggregates["achieved"] = {
                "field_key": "achieved",
                "field_type": "boolean",
                "mode": "count",
                "unit_snapshot": None,
                "has_entries": True,
                "count": cnt,
                "value": cnt,
                "achieved_count": ach,
                "not_achieved_count": cnt - ach,
                "achievement_rate": _quant_str(Decimal(ach) / Decimal(cnt), 4),
                "latest": outcomes[-1],
            }
    return aggregates, primary_value


def _week_start_for(d: date, week_start_day: int) -> date:
    """Return start date of week containing d. week_start_day uses 0=Sun, 1=Mon..6=Sat."""
    # Python date.weekday(): Mon=0..Sun=6 -> convert to Sun=0..Sat=6
    sun_based = (d.weekday() + 1) % 7
    delta = (sun_based - week_start_day) % 7
    return d - timedelta(days=delta)


def _bucket_key_and_range(
    d: date,
    period: str,
    from_date: date,
    to_date: date,
    week_start_day: int,
) -> tuple[str, date, date]:
    if period == "daily":
        return d.isoformat(), d, d
    if period == "weekly":
        ws = _week_start_for(d, week_start_day)
        return ws.isoformat(), ws, ws + timedelta(days=6)
    if period == "monthly":
        first = d.replace(day=1)
        if first.month == 12:
            last = first.replace(year=first.year + 1, month=1, day=1) - timedelta(days=1)
        else:
            last = first.replace(month=first.month + 1, day=1) - timedelta(days=1)
        return first.strftime("%Y-%m"), first, last
    # custom
    return f"{from_date.isoformat()}..{to_date.isoformat()}", from_date, to_date


def _iter_expected_buckets(
    period: str,
    from_date: date,
    to_date: date,
    week_start_day: int,
) -> list[tuple[str, date, date]]:
    if period == "custom":
        return [(f"{from_date.isoformat()}..{to_date.isoformat()}", from_date, to_date)]
    buckets: list[tuple[str, date, date]] = []
    seen: set[str] = set()
    cur = from_date
    while cur <= to_date:
        key, b_start, b_end = _bucket_key_and_range(cur, period, from_date, to_date, week_start_day)
        if key not in seen:
            seen.add(key)
            buckets.append((key, b_start, b_end))
        cur += timedelta(days=1)
    return buckets


def _group_entries(
    entries: Sequence[EntryRecord],
    group_spec: FieldSpec,
) -> tuple[list[dict[str, Any]], bool, str | None]:
    """Group entries by field value. Returns (groups, is_disjoint_partition, overlap_notice)."""
    is_disjoint = group_spec.field_type != "multi_select"
    overlap_notice = (
        None
        if is_disjoint
        else (
            "Non-disjoint multi_select grouping: an entry with multiple tags appears in each "
            "matching group. Group totals may overlap and must not be added together."
        )
    )
    grouped: dict[str | None, list[EntryRecord]] = defaultdict(list)
    for entry in entries:
        raw = entry.values_json.get(group_spec.field_key)
        if raw is None or raw == "" or (isinstance(raw, list) and len(raw) == 0):
            grouped[None].append(entry)
        elif group_spec.field_type == "multi_select" and isinstance(raw, list):
            for tag in {str(x) for x in raw}:
                grouped[tag].append(entry)
        elif group_spec.field_type == "text":
            trimmed = str(raw).strip()
            grouped[trimmed if trimmed else None].append(entry)
        elif group_spec.field_type == "boolean":
            grouped["true" if raw is True else "false"].append(entry)
        else:
            grouped[str(raw)].append(entry)

    # Deterministic ordering: non-null ascending by key, uncategorized (None) last
    ordered_keys: list[str | None] = list(sorted(k for k in grouped if k is not None))
    if None in grouped:
        ordered_keys.append(None)

    out: list[dict[str, Any]] = []
    for key in ordered_keys:
        out.append({"group_key": key, "entries": grouped[key]})
    return out, is_disjoint, overlap_notice


def compute_tracker_aggregations(
    *,
    entries: Sequence[EntryRecord],
    fields: Sequence[FieldSpec],
    tracking_mode: str,
    period: str,
    from_date: date,
    to_date: date,
    week_start_day: int = 1,
    field_keys: Sequence[str] | None = None,
    aggregation_override: str | None = None,
    group_by_field_key: str | None = None,
) -> dict[str, Any]:
    """Compute deterministic period & optional group-wise Decimal aggregations (ARD-15)."""
    if period not in ALLOWED_PERIODS:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message="period must be one of daily, weekly, monthly, custom.",
        )
    if from_date > to_date:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message="'from' date must be <= 'to' date.",
        )
    if (to_date - from_date).days + 1 > MAX_AGGREGATION_WINDOW_DAYS:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message=f"Aggregation range cannot exceed {MAX_AGGREGATION_WINDOW_DAYS} days.",
        )

    active_fields = [f for f in fields if not f.is_archived]
    by_key = {f.field_key: f for f in active_fields}

    if field_keys:
        selected_fields: list[FieldSpec] = []
        for fk in field_keys:
            if fk not in by_key:
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="UNKNOWN_FIELD_KEY",
                    message=f"Unknown or archived field key '{fk}'.",
                )
            selected_fields.append(by_key[fk])
    else:
        selected_fields = active_fields

    # On yes_no trackers, validate aggregation override never attempts numeric agg on achieved
    # and never silently aggregates observed_value.
    if tracking_mode == "yes_no" and field_keys and "observed_value" in field_keys:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="INCOMPATIBLE_AGGREGATION_MODE",
            message=(
                "observed_value on yes_no trackers cannot be aggregated as a standalone metric."
            ),
        )

    # Validate mode_override compatibility eagerly across selected fields
    if aggregation_override is not None:
        if aggregation_override not in ALLOWED_AGGREGATION_MODES:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message=f"Unsupported aggregation '{aggregation_override}'.",
            )
        for spec in selected_fields:
            if (
                spec.field_type not in NUMERIC_FIELD_TYPES
                and aggregation_override in NUMERIC_AGGREGATION_MODES
            ):
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="INCOMPATIBLE_AGGREGATION_MODE",
                    message=(
                        f"Aggregation '{aggregation_override}' is incompatible with field "
                        f"'{spec.field_key}' (type '{spec.field_type}')."
                    ),
                )

    group_spec: FieldSpec | None = None
    if group_by_field_key is not None:
        group_spec = by_key.get(group_by_field_key)
        if group_spec is None:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="UNKNOWN_FIELD_KEY",
                message=f"Unknown group_by_field_key '{group_by_field_key}'.",
            )
        if group_spec.field_type not in ("select", "multi_select", "boolean", "rating", "text"):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message=(
                    f"group_by_field_key does not support field type '{group_spec.field_type}'."
                ),
            )

    # Filter strictly by persisted record_date and sort deterministically
    in_window = sorted(
        [e for e in entries if from_date <= e.record_date <= to_date],
        key=lambda e: (e.record_date, e.occurred_at_sort),
    )

    by_bucket: dict[str, list[EntryRecord]] = defaultdict(list)
    for entry in in_window:
        b_key, _s, _e = _bucket_key_and_range(
            entry.record_date, period, from_date, to_date, week_start_day
        )
        by_bucket[b_key].append(entry)

    def _summarize_entries(subset: Sequence[EntryRecord]) -> dict[str, Any]:
        fields_out: dict[str, Any] = {}
        for spec in selected_fields:
            fields_out[spec.field_key] = _compute_single_field_stats(
                subset, spec, mode_override=aggregation_override
            )
        out: dict[str, Any] = {
            "has_entries": len(subset) > 0,
            "entry_count": len(subset),
            "fields": fields_out,
        }
        if tracking_mode == "yes_no":
            outcomes = [
                e.primary_boolean_value for e in subset if e.primary_boolean_value is not None
            ]
            cnt = len(outcomes)
            ach = sum(1 for x in outcomes if x)
            out["yes_no_summary"] = {
                "count": cnt,
                "achieved_count": ach,
                "not_achieved_count": cnt - ach,
                "achievement_rate": _quant_str(Decimal(ach) / Decimal(cnt), 4) if cnt > 0 else None,
            }
        return out

    bucket_list: list[dict[str, Any]] = []
    for b_key, b_start, b_end in _iter_expected_buckets(period, from_date, to_date, week_start_day):
        subset = by_bucket.get(b_key, [])
        bucket_list.append(
            {
                "period_key": b_key,
                "start_date": b_start.isoformat(),
                "end_date": b_end.isoformat(),
                **_summarize_entries(subset),
            }
        )

    groups_out: list[dict[str, Any]] | None = None
    is_disjoint = True
    overlap_notice: str | None = None
    if group_spec is not None:
        raw_groups, is_disjoint, overlap_notice = _group_entries(in_window, group_spec)
        total_entries = len(in_window)
        # For disjoint numeric share_pct, pick primary numeric field (or first selected numeric)
        share_field = next(
            (
                f
                for f in selected_fields
                if f.is_primary_metric and f.field_type in NUMERIC_FIELD_TYPES
            ),
            next((f for f in selected_fields if f.field_type in NUMERIC_FIELD_TYPES), None),
        )
        grand_sum: Decimal | None = None
        if is_disjoint and share_field is not None:
            all_decs = _extract_decimals(in_window, share_field.field_key)
            if all_decs:
                grand_sum = sum(all_decs, Decimal("0"))

        groups_out = []
        for g in raw_groups:
            summary = _summarize_entries(g["entries"])
            share_pct: str | None = None
            if is_disjoint:
                if share_field is not None and grand_sum is not None and grand_sum > Decimal("0"):
                    grp_sum_s = summary["fields"][share_field.field_key]["sum"]
                    if grp_sum_s is not None:
                        share_pct = _quant_str(
                            (Decimal(str(grp_sum_s)) / grand_sum) * Decimal("100"),
                            2,
                        )
                    else:
                        share_pct = "0.00"
                elif total_entries > 0:
                    share_pct = _quant_str(
                        (Decimal(len(g["entries"])) / Decimal(total_entries)) * Decimal("100"),
                        2,
                    )
            groups_out.append(
                {
                    "group_key": g["group_key"],
                    "label": g["group_key"] if g["group_key"] is not None else "Uncategorized",
                    "share_pct": share_pct,
                    **summary,
                }
            )

    return {
        "period": period,
        "from_date": from_date.isoformat(),
        "to_date": to_date.isoformat(),
        "week_start_day": week_start_day,
        "totals": _summarize_entries(in_window),
        "buckets": bucket_list,
        "group_by_field_key": group_by_field_key,
        "is_disjoint_partition": is_disjoint,
        "overlap_notice": overlap_notice,
        "groups": groups_out,
    }
