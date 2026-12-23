"""Schedule evaluation and deterministic calendar status resolution (ARD-10, ARD-14, ARD-15)."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from app.modules.trackers.target_evaluator import compare_decimal

DEFAULT_STATUS_CONFIG: dict[str, dict[str, str]] = {
    "complete": {"label": "On Track", "status_kind": "complete", "color_token": "emerald"},
    "partial": {"label": "Partial", "status_kind": "partial", "color_token": "amber"},
    "missed": {"label": "Missed", "status_kind": "missed", "color_token": "rose"},
    "neutral": {"label": "Rest / Neutral", "status_kind": "neutral", "color_token": "slate"},
    "unlogged": {"label": "Unlogged", "status_kind": "unlogged", "color_token": "#1F2631"},
}

YES_NO_CONFLICT_POLICIES: frozenset[str] = frozenset(
    {"partial", "all_achieved", "any_achieved", "latest"}
)


@dataclass(frozen=True)
class ResolvedStatus:
    status_key: str
    status_label_snapshot: str
    status_kind: str  # complete | partial | missed | neutral | unlogged
    status_source: str  # entry | manual_mark | exemption | unlogged
    status_color_token: str
    completion_ratio: Decimal | None = None
    target_value: Decimal | None = None


def is_tracker_scheduled(schedule_json: Mapping[str, Any], record_date: date) -> bool:
    """Evaluate whether a tracker is scheduled on record_date."""
    stype = str(schedule_json.get("type", "daily"))
    if stype in ("daily", "flexible", "weekly_target"):
        return True
    if stype == "weekdays":
        days = schedule_json.get("days")
        if isinstance(days, list) and days:
            # Accept ISO weekday ints (0=Mon..6=Sun) matching date.weekday()
            return record_date.weekday() in {int(d) for d in days if isinstance(d, int)}
        return record_date.weekday() < 5
    return True


def _bucket_meta(
    status_config_json: Mapping[str, Any],
    key: str,
    fallback_kind: str,
    fallback_label: str,
    fallback_color: str,
) -> tuple[str, str, str]:
    raw = status_config_json.get(key)
    if isinstance(raw, Mapping):
        label = str(raw.get("label") or fallback_label)[:60]
        kind = str(raw.get("status_kind") or fallback_kind)
        if kind not in ("complete", "partial", "missed", "neutral", "unlogged"):
            kind = fallback_kind
        color = str(raw.get("color_token") or fallback_color)[:24]
        return label, kind, color
    return fallback_label, fallback_kind, fallback_color


def resolve_day_status(
    *,
    tracking_mode: str,
    status_config_json: Mapping[str, Any],
    target_config_json: Mapping[str, Any] | None,
    is_scheduled: bool,
    is_exempt: bool,
    entry_count: int,
    entries_achieved: Sequence[bool],
    latest_status_override: str | None,
    manual_mark: Mapping[str, Any] | None,
    aggregated_value: Decimal | None,
    completion_ratio_hint: Decimal | None,
    rating_status_kind_hint: str | None,
) -> ResolvedStatus:
    """Resolve daily summary status using strict deterministic precedence."""
    # (a1) Explicit per-tracker manual calendar mark (never mutates tracker_entries)
    if manual_mark is not None:
        return ResolvedStatus(
            status_key=str(manual_mark["status_key"]),
            status_label_snapshot=str(manual_mark["status_label_snapshot"])[:60],
            status_kind=str(manual_mark["status_kind"]),
            status_source="manual_mark",
            status_color_token=str(manual_mark["color_token_snapshot"])[:24],
            completion_ratio=completion_ratio_hint,
        )

    # (a2) Explicit entry status_override_key
    if latest_status_override and entry_count > 0:
        label, kind, color = _bucket_meta(
            status_config_json,
            latest_status_override,
            "neutral",
            latest_status_override.replace("_", " ").title(),
            "#475569",
        )
        return ResolvedStatus(
            status_key=latest_status_override,
            status_label_snapshot=label,
            status_kind=kind,
            status_source="entry",
            status_color_token=color,
            completion_ratio=completion_ratio_hint,
        )

    # (b) Day-level exemption (daily_records)
    if is_exempt:
        label, _k, color = _bucket_meta(
            status_config_json,
            "neutral",
            "neutral",
            "Rest / Neutral",
            "slate",
        )
        return ResolvedStatus(
            status_key="neutral",
            status_label_snapshot=label,
            status_kind="neutral",
            status_source="exemption",
            status_color_token=color,
            completion_ratio=None,
        )

    # (c) Zero entries -> unscheduled neutral or unlogged (never missed!)
    if entry_count == 0:
        if not is_scheduled:
            label, _k, color = _bucket_meta(
                status_config_json,
                "neutral",
                "neutral",
                "Not Scheduled",
                "slate",
            )
            return ResolvedStatus(
                status_key="neutral",
                status_label_snapshot=label,
                status_kind="neutral",
                status_source="unlogged",
                status_color_token=color,
                completion_ratio=None,
            )
        label, _k, color = _bucket_meta(
            status_config_json,
            "unlogged",
            "unlogged",
            "Unlogged",
            "#1F2631",
        )
        return ResolvedStatus(
            status_key="unlogged",
            status_label_snapshot=label,
            status_kind="unlogged",
            status_source="unlogged",
            status_color_token=color,
            completion_ratio=None,
        )

    # (d1) Universal yes_no deterministic rollup (ARD-15)
    if tracking_mode == "yes_no" and entries_achieved:
        n = len(entries_achieved)
        a = sum(1 for x in entries_achieved if x)
        f = n - a
        ratio = (Decimal(a) / Decimal(n)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
        target_dec = (
            Decimal(str(target_config_json["target_value"]))
            if target_config_json
            and target_config_json.get("kind") == "threshold_condition"
            and target_config_json.get("target_value") is not None
            else None
        )
        if a == n:
            label, _k, color = _bucket_meta(
                status_config_json,
                "complete",
                "complete",
                "Achieved",
                "emerald",
            )
            return ResolvedStatus(
                status_key="achieved",
                status_label_snapshot=label,
                status_kind="complete",
                status_source="entry",
                status_color_token=color,
                completion_ratio=Decimal("1.0000"),
                target_value=target_dec,
            )
        if f == n:
            label, _k, color = _bucket_meta(
                status_config_json,
                "missed",
                "missed",
                "Not Achieved",
                "rose",
            )
            return ResolvedStatus(
                status_key="not_achieved",
                status_label_snapshot=label,
                status_kind="missed",
                status_source="entry",
                status_color_token=color,
                completion_ratio=Decimal("0.0000"),
                target_value=target_dec,
            )
        # Conflicting multi_entry yes_no day (0 < a < n)
        policy = str(status_config_json.get("multi_entry_conflict_policy", "partial"))
        if policy not in YES_NO_CONFLICT_POLICIES:
            policy = "partial"
        if policy == "all_achieved":
            label, _k, color = _bucket_meta(
                status_config_json, "missed", "missed", "Not Achieved", "rose"
            )
            return ResolvedStatus(
                status_key="not_achieved",
                status_label_snapshot=label,
                status_kind="missed",
                status_source="entry",
                status_color_token=color,
                completion_ratio=ratio,
                target_value=target_dec,
            )
        if policy == "any_achieved":
            label, _k, color = _bucket_meta(
                status_config_json, "complete", "complete", "Achieved", "emerald"
            )
            return ResolvedStatus(
                status_key="achieved",
                status_label_snapshot=label,
                status_kind="complete",
                status_source="entry",
                status_color_token=color,
                completion_ratio=ratio,
                target_value=target_dec,
            )
        if policy == "latest":
            last = entries_achieved[-1]
            if last:
                label, _k, color = _bucket_meta(
                    status_config_json, "complete", "complete", "Achieved", "emerald"
                )
                return ResolvedStatus(
                    status_key="achieved",
                    status_label_snapshot=label,
                    status_kind="complete",
                    status_source="entry",
                    status_color_token=color,
                    completion_ratio=ratio,
                    target_value=target_dec,
                )
            label, _k, color = _bucket_meta(
                status_config_json, "missed", "missed", "Not Achieved", "rose"
            )
            return ResolvedStatus(
                status_key="not_achieved",
                status_label_snapshot=label,
                status_kind="missed",
                status_source="entry",
                status_color_token=color,
                completion_ratio=ratio,
                target_value=target_dec,
            )
        # Default: partial / mixed_achieved
        label, _k, color = _bucket_meta(status_config_json, "partial", "partial", "Mixed", "amber")
        return ResolvedStatus(
            status_key="mixed_achieved",
            status_label_snapshot=label,
            status_kind="partial",
            status_source="entry",
            status_color_token=color,
            completion_ratio=ratio,
            target_value=target_dec,
        )

    # (d2) manual_input: respect rating hint if present, else complete (entry logged)
    if rating_status_kind_hint in ("complete", "partial", "missed", "neutral"):
        label, _k, color = _bucket_meta(
            status_config_json,
            rating_status_kind_hint,
            rating_status_kind_hint,
            rating_status_kind_hint.title(),
            DEFAULT_STATUS_CONFIG[rating_status_kind_hint]["color_token"],
        )
        return ResolvedStatus(
            status_key=rating_status_kind_hint,
            status_label_snapshot=label,
            status_kind=rating_status_kind_hint,
            status_source="entry",
            status_color_token=color,
            completion_ratio=completion_ratio_hint,
        )

    # If manual_input has a numeric completion_ratio_hint (e.g., checklist)
    if completion_ratio_hint is not None:
        if completion_ratio_hint >= Decimal("1.0000"):
            bucket = "complete"
        elif completion_ratio_hint > Decimal("0"):
            bucket = "partial"
        else:
            bucket = "missed"
        label, _k, color = _bucket_meta(
            status_config_json,
            bucket,
            bucket,
            DEFAULT_STATUS_CONFIG[bucket]["label"],
            DEFAULT_STATUS_CONFIG[bucket]["color_token"],
        )
        return ResolvedStatus(
            status_key=bucket,
            status_label_snapshot=label,
            status_kind=bucket,
            status_source="entry",
            status_color_token=color,
            completion_ratio=completion_ratio_hint,
        )

    # Default informational reference_target never forces missed/complete
    target_val: Decimal | None = None
    if (
        target_config_json
        and target_config_json.get("kind") == "reference_target"
        and target_config_json.get("target_value") is not None
    ):
        target_val = Decimal(str(target_config_json["target_value"]))
        # Informational only (auto_evaluate_status=False)
        _ = compare_decimal

    label, _k, color = _bucket_meta(
        status_config_json,
        "complete",
        "complete",
        "Logged",
        "emerald",
    )
    return ResolvedStatus(
        status_key="complete",
        status_label_snapshot=label,
        status_kind="complete",
        status_source="entry",
        status_color_token=color,
        completion_ratio=Decimal("1.0000"),
        target_value=target_val,
    )
