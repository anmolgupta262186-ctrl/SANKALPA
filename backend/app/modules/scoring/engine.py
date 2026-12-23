"""Pure deterministic exact-Decimal Scoring v2.0.0 engine (ARD-05, ARD-09, SCORING.md).

Zero DB I/O, zero float arithmetic, zero eval()/exec(). All scores use ROUND_HALF_UP.
"""

import re
import uuid
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from app.modules.trackers.rating_engine import evaluate_rating
from app.modules.trackers.validator import FieldSpec, parse_exact_decimal

Q2 = Decimal("0.01")
ZERO = Decimal("0.00")
TEN = Decimal("10.00")
HUNDRED = Decimal("100.00")
_HHMM_RE = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d$")

_GOAL_PRIORITY_WEIGHTS: dict[str, Decimal] = {
    "daily_high": Decimal("2.00"),
    "p1": Decimal("2.00"),
    "daily_normal": Decimal("1.50"),
    "p2": Decimal("1.50"),
    "weekly_milestone": Decimal("1.00"),
    "long_term": Decimal("1.00"),
    "p3": Decimal("1.00"),
}


def q2(value: Decimal) -> Decimal:
    return value.quantize(Q2, rounding=ROUND_HALF_UP)


def clamp(value: Decimal, low: Decimal, high: Decimal) -> Decimal:
    if value < low:
        return low
    if value > high:
        return high
    return value


def _to_minutes_if_hhmm(raw: Any) -> Decimal | None:
    if raw is None:
        return None
    if isinstance(raw, str) and _HHMM_RE.match(raw.strip()):
        hh, mm = raw.strip().split(":")
        return Decimal(int(hh) * 60 + int(mm))
    try:
        return parse_exact_decimal(raw, "value")
    except Exception:
        return None


def _mod1440(x: Decimal) -> Decimal:
    """Euclidean modulo 1440 for Decimal (Decimal.__mod__ preserves dividend sign)."""
    day = Decimal("1440")
    r = x % day
    return r + day if r < Decimal("0") else r


def _circular_minute_distance(val: Decimal, min_t: Decimal, max_t: Decimal) -> Decimal:
    """Shortest distance from val to [min_t, max_t] around a 1440-minute clock."""
    v = _mod1440(val)
    lo = _mod1440(min_t)
    hi = _mod1440(max_t)
    if lo <= hi:
        if lo <= v <= hi:
            return Decimal("0")
        d_lo = min(_mod1440(lo - v), _mod1440(v - lo))
        d_hi = min(_mod1440(v - hi), _mod1440(hi - v))
        return min(d_lo, d_hi)
    # Wrapping band e.g. 22:45..00:15
    if v >= lo or v <= hi:
        return Decimal("0")
    return min(_mod1440(lo - v), _mod1440(v - hi))


@dataclass(frozen=True)
class EntryData:
    values_json: Mapping[str, Any]
    primary_boolean_value: bool | None
    occurred_at_sort: str


@dataclass(frozen=True)
class TrackerDayInput:
    tracker_id: uuid.UUID
    tracker_name: str
    tracking_mode: str
    visibility: str
    workspace_id: uuid.UUID | None
    workspace_name: str | None
    category_id: uuid.UUID | None
    category_name: str | None
    weight: Decimal
    rule_type: str | None
    scoring_config_json: Mapping[str, Any] | None
    fields: Sequence[FieldSpec]
    is_scheduled: bool
    is_exempt: bool
    entries: Sequence[EntryData]


@dataclass(frozen=True)
class TrackerScoreResult:
    tracker_id: uuid.UUID
    tracker_name: str
    weight: Decimal
    rule_type: str
    score: Decimal | None  # 0.00..10.00 or None
    data_status: str  # logged | partial | rest_exempt | missing | not_scheduled
    inputs_snapshot_json: dict[str, Any]


@dataclass(frozen=True)
class GroupScoreSummary:
    group_id: str | None
    group_name: str
    score: Decimal | None  # 0.00..100.00 or None
    coverage_pct: Decimal
    active_count: int
    scheduled_count: int
    is_valid: bool


@dataclass(frozen=True)
class DailyScoreComputation:
    record_date: date
    formula_version: str
    total_score: Decimal | None
    coverage_pct: Decimal
    min_coverage_pct_snapshot: Decimal
    active_trackers_count: int
    scheduled_scored_count: int
    is_valid_day: bool
    output_quality_index: Decimal | None
    missing_policy_used: str
    tracker_results: list[TrackerScoreResult]
    workspace_summaries: list[GroupScoreSummary]
    category_summaries: list[GroupScoreSummary]
    config_snapshot_json: dict[str, Any]


def _aggregate_field_value(
    field_key: str,
    spec: FieldSpec | None,
    entries: Sequence[EntryData],
) -> tuple[Any, str | None]:
    """Return (aggregated_value, unit) for field_key across a day's entries."""
    if not entries:
        return None, spec.unit if spec else None
    ordered = sorted(entries, key=lambda e: e.occurred_at_sort)
    present_vals = [e.values_json.get(field_key) for e in ordered if field_key in e.values_json]
    present_vals = [v for v in present_vals if v is not None]
    if not present_vals:
        return None, spec.unit if spec else None

    ftype = spec.field_type if spec else None
    mode = spec.aggregation_mode if spec else "latest"

    if ftype in ("number", "duration", "currency", "rating"):
        nums: list[Decimal] = []
        for v in present_vals:
            try:
                nums.append(parse_exact_decimal(v, field_key))
            except Exception:
                continue
        if not nums:
            return None, spec.unit if spec else None
        if mode == "sum":
            return sum(nums, Decimal("0")), spec.unit if spec else None
        if mode == "avg":
            return sum(nums, Decimal("0")) / Decimal(len(nums)), spec.unit if spec else None
        if mode == "min":
            return min(nums), spec.unit if spec else None
        if mode == "max":
            return max(nums), spec.unit if spec else None
        if mode == "count":
            return Decimal(len(nums)), spec.unit if spec else None
        return nums[-1], spec.unit if spec else None

    if mode == "count":
        return Decimal(len(present_vals)), spec.unit if spec else None
    return present_vals[-1], spec.unit if spec else None


def _eval_single_rule(
    rule_type: str,
    cfg: Mapping[str, Any],
    *,
    field_map: Mapping[str, FieldSpec],
    entries: Sequence[EntryData],
    tracking_mode: str,
) -> tuple[Decimal | None, str, dict[str, Any]]:
    """Evaluate one declarative rule on a day's entries.

    Returns (score_0_10 | None, status: 'logged'|'partial'|'missing', trace_dict).
    """
    field_key = str(cfg.get("field_key") or ("achieved" if tracking_mode == "yes_no" else ""))
    spec = field_map.get(field_key)

    if rule_type == "binary":
        target_bool = bool(cfg.get("target_value", True))
        if tracking_mode == "yes_no":
            bools = [
                e.primary_boolean_value for e in entries if e.primary_boolean_value is not None
            ]
        else:
            raw_vals = [
                e.values_json.get(field_key)
                for e in entries
                if isinstance(e.values_json.get(field_key), bool)
            ]
            bools = [bool(v) for v in raw_vals]
        if not bools:
            return (
                None,
                "missing",
                {"rule_type": rule_type, "field_key": field_key, "status": "missing"},
            )
        matched_count = sum(1 for b in bools if b == target_bool)
        if len(bools) > 1 and 0 < matched_count < len(bools):
            score = q2(clamp((Decimal(matched_count) / Decimal(len(bools))) * TEN, ZERO, TEN))
            return (
                score,
                "partial",
                {
                    "rule_type": rule_type,
                    "field_key": field_key,
                    "matched_count": matched_count,
                    "total_count": len(bools),
                    "target_value": target_bool,
                    "explanation": f"{matched_count}/{len(bools)} matched target -> {score:.2f}/10",
                },
            )
        final_match = matched_count == len(bools)
        score = TEN if final_match else ZERO
        return (
            score,
            "logged",
            {
                "rule_type": rule_type,
                "field_key": field_key,
                "input_value": bools[-1],
                "target_value": target_bool,
                "explanation": (
                    f"{'Matched' if final_match else 'Missed'} target "
                    f"({target_bool}) -> {score:.2f}/10"
                ),
            },
        )

    if rule_type == "checklist_ratio":
        # Case A: multi-entry boolean goals (e.g. starter.goal_completion)
        if spec is not None and spec.field_type == "boolean":
            pfk = str(cfg.get("priority_field_key") or "")
            num_w = Decimal("0")
            den_w = Decimal("0")
            done_cnt = 0
            total_cnt = 0
            for e in entries:
                if field_key not in e.values_json or not isinstance(e.values_json[field_key], bool):
                    continue
                total_cnt += 1
                p_key = str(e.values_json.get(pfk) or "") if pfk else ""
                w = _GOAL_PRIORITY_WEIGHTS.get(p_key, Decimal("1.00"))
                den_w += w
                if e.values_json[field_key] is True:
                    num_w += w
                    done_cnt += 1
            if total_cnt == 0 or den_w == ZERO:
                return (
                    None,
                    "missing",
                    {"rule_type": rule_type, "field_key": field_key, "status": "missing"},
                )
            score = q2(clamp((num_w / den_w) * TEN, ZERO, TEN))
            st = "logged"
            return (
                score,
                st,
                {
                    "rule_type": rule_type,
                    "field_key": field_key,
                    "done_count": done_cnt,
                    "total_count": total_cnt,
                    "weighted_ratio": f"{(num_w / den_w):.4f}",
                    "explanation": f"{done_cnt}/{total_cnt} completed (weighted) -> {score:.2f}/10",
                },
            )

        # Case B: checklist field array
        raw_cl, _u = _aggregate_field_value(field_key, spec, entries)
        if not isinstance(raw_cl, list) or len(raw_cl) == 0:
            return (
                None,
                "missing",
                {"rule_type": rule_type, "field_key": field_key, "status": "missing"},
            )
        core_w = Decimal(str(cfg.get("core_weight", "1.50")))
        std_w = Decimal(str(cfg.get("standard_weight", "1.00")))
        meta_items = {
            str(item.get("id")): item
            for item in (spec.validation_json.get("items", []) if spec else [])
            if isinstance(item, Mapping)
        }
        num_w = Decimal("0")
        den_w = Decimal("0")
        done_cnt = 0
        for item in raw_cl:
            if not isinstance(item, Mapping):
                continue
            item_id = str(item.get("id", ""))
            is_core = bool(item.get("is_core", meta_items.get(item_id, {}).get("is_core", False)))
            w = core_w if is_core else std_w
            den_w += w
            if item.get("done") is True:
                num_w += w
                done_cnt += 1
        if den_w == ZERO:
            return (
                None,
                "missing",
                {"rule_type": rule_type, "field_key": field_key, "status": "missing"},
            )
        score = q2(clamp((num_w / den_w) * TEN, ZERO, TEN))
        return (
            score,
            "logged",
            {
                "rule_type": rule_type,
                "field_key": field_key,
                "done_count": done_cnt,
                "total_count": len(raw_cl),
                "explanation": f"Checklist {done_cnt}/{len(raw_cl)} weighted -> {score:.2f}/10",
            },
        )

    agg_val, unit = _aggregate_field_value(field_key, spec, entries)
    if agg_val is None:
        return (
            None,
            "missing",
            {"rule_type": rule_type, "field_key": field_key, "status": "missing"},
        )

    if rule_type == "range_tiers":
        res = evaluate_rating(
            cfg,
            input_value=agg_val,
            unit=unit,
            entry_count=len(entries),
            is_exempt=False,
        )
        if res.computed_rating is None:
            return (
                None,
                "missing",
                {
                    "rule_type": rule_type,
                    "field_key": field_key,
                    "status": res.explanation.get("status", "missing"),
                    "explanation": res.explanation.get("summary", "No matching tier."),
                },
            )
        norm_10_str = res.explanation.get("normalized_10")
        score = q2(clamp(Decimal(str(norm_10_str)), ZERO, TEN))
        return (
            score,
            "logged",
            {
                "rule_type": rule_type,
                "field_key": field_key,
                "input_value": str(agg_val),
                "unit": unit,
                "raw_rating": str(res.computed_rating),
                "scale_max": str(res.rating_scale_max),
                "matched_tier": res.explanation.get("matched_tier"),
                "explanation": res.explanation.get("summary", ""),
            },
        )

    if rule_type == "threshold_linear":
        val = parse_exact_decimal(agg_val, field_key)
        target = Decimal(str(cfg["target"]))
        score = q2(clamp((val / target) * TEN, ZERO, TEN))
        u_str = f" {unit}" if unit else ""
        return (
            score,
            "logged",
            {
                "rule_type": rule_type,
                "field_key": field_key,
                "input_value": str(val),
                "target": str(target),
                "unit": unit,
                "explanation": f"{val}{u_str} / {target}{u_str} -> {score:.2f}/10",
            },
        )

    if rule_type == "cap_decay":
        val = parse_exact_decimal(agg_val, field_key)
        limit = Decimal(str(cfg["limit"]))
        hard_cap = Decimal(str(cfg["hard_cap"]))
        if val <= limit:
            score = TEN
        elif val >= hard_cap:
            score = ZERO
        else:
            score = q2(clamp(((hard_cap - val) / (hard_cap - limit)) * TEN, ZERO, TEN))
        u_str = f" {unit}" if unit else ""
        return (
            score,
            "logged",
            {
                "rule_type": rule_type,
                "field_key": field_key,
                "input_value": str(val),
                "limit": str(limit),
                "hard_cap": str(hard_cap),
                "unit": unit,
                "explanation": f"{val}{u_str} (limit {limit}, cap {hard_cap}) -> {score:.2f}/10",
            },
        )

    if rule_type == "target_band":
        is_tod = spec is not None and spec.field_type == "time_of_day"
        min_t = (
            _to_minutes_if_hhmm(cfg["min_target"])
            if is_tod
            else parse_exact_decimal(cfg["min_target"], "min_target")
        )
        max_t = (
            _to_minutes_if_hhmm(cfg["max_target"])
            if is_tod
            else parse_exact_decimal(cfg["max_target"], "max_target")
        )
        band_val: Decimal | None = (
            _to_minutes_if_hhmm(agg_val) if is_tod else parse_exact_decimal(agg_val, field_key)
        )
        if band_val is None or min_t is None or max_t is None:
            return (
                None,
                "missing",
                {"rule_type": rule_type, "field_key": field_key, "status": "missing"},
            )
        if is_tod:
            dist = _circular_minute_distance(band_val, min_t, max_t)
        elif min_t <= band_val <= max_t:
            dist = Decimal("0")
        else:
            dist = (min_t - band_val) if band_val < min_t else (band_val - max_t)
        if dist == Decimal("0"):
            score = TEN
        else:
            default_span = _mod1440(max_t - min_t) if is_tod else (max_t - min_t)
            max_dev = (
                Decimal(str(cfg["max_deviation"]))
                if cfg.get("max_deviation") is not None
                else max(Decimal("1"), default_span)
            )
            score = q2(clamp((Decimal("1") - (dist / max_dev)) * TEN, ZERO, TEN))
        u_str = f" {unit}" if unit else ""
        return (
            score,
            "logged",
            {
                "rule_type": rule_type,
                "field_key": field_key,
                "input_value": str(agg_val),
                "min_target": str(cfg["min_target"]),
                "max_target": str(cfg["max_target"]),
                "unit": unit,
                "explanation": (
                    f"{agg_val}{u_str} vs band [{cfg['min_target']}, "
                    f"{cfg['max_target']}] -> {score:.2f}/10"
                ),
            },
        )

    if rule_type == "scale_linear":
        val = parse_exact_decimal(agg_val, field_key)
        min_v = Decimal(str(cfg.get("min", "1")))
        max_v = Decimal(str(cfg.get("max", "5")))
        score = q2(clamp(((val - min_v) / (max_v - min_v)) * TEN, ZERO, TEN))
        return (
            score,
            "logged",
            {
                "rule_type": rule_type,
                "field_key": field_key,
                "input_value": str(val),
                "min": str(min_v),
                "max": str(max_v),
                "explanation": f"{val} on [{min_v}, {max_v}] -> {score:.2f}/10",
            },
        )

    return (
        None,
        "missing",
        {"rule_type": rule_type, "field_key": field_key, "status": "unsupported"},
    )


def evaluate_tracker_day(inp: TrackerDayInput) -> TrackerScoreResult:
    """Evaluate one opted-in tracker for one record_date (exact Decimal)."""
    rule_type = inp.rule_type or "unconfigured"
    is_private = inp.visibility == "private"
    cfg = inp.scoring_config_json or {}
    output_quality = bool(cfg.get("output_quality", False))

    base_meta: dict[str, Any] = {
        "workspace_id": str(inp.workspace_id) if inp.workspace_id else None,
        "workspace_name": inp.workspace_name,
        "category_id": str(inp.category_id) if inp.category_id else None,
        "category_name": inp.category_name,
        "is_private": is_private,
        "output_quality": output_quality,
        "entry_count": len(inp.entries),
    }

    if inp.is_exempt:
        return TrackerScoreResult(
            tracker_id=inp.tracker_id,
            tracker_name=inp.tracker_name,
            weight=inp.weight,
            rule_type=rule_type,
            score=None,
            data_status="rest_exempt",
            inputs_snapshot_json={**base_meta, "explanation": "Exempted (rest/sick/travel day)."},
        )

    if not inp.entries:
        if not inp.is_scheduled:
            return TrackerScoreResult(
                tracker_id=inp.tracker_id,
                tracker_name=inp.tracker_name,
                weight=inp.weight,
                rule_type=rule_type,
                score=None,
                data_status="not_scheduled",
                inputs_snapshot_json={**base_meta, "explanation": "Not scheduled for this date."},
            )
        return TrackerScoreResult(
            tracker_id=inp.tracker_id,
            tracker_name=inp.tracker_name,
            weight=inp.weight,
            rule_type=rule_type,
            score=None,
            data_status="missing",
            inputs_snapshot_json={
                **base_meta,
                "explanation": "Unlogged scheduled tracker (never counted as 0).",
            },
        )

    if inp.rule_type is None or inp.scoring_config_json is None:
        return TrackerScoreResult(
            tracker_id=inp.tracker_id,
            tracker_name=inp.tracker_name,
            weight=inp.weight,
            rule_type="unconfigured",
            score=None,
            data_status="missing",
            inputs_snapshot_json={
                **base_meta,
                "explanation": "Scoring rule not configured yet.",
            },
        )

    field_map = {f.field_key: f for f in inp.fields}

    if inp.rule_type == "composite_weighted":
        components = inp.scoring_config_json.get("components", [])
        active_num = Decimal("0")
        active_w = Decimal("0")
        sub_scores: list[dict[str, Any]] = []
        missing_count = 0
        any_partial = False
        for comp in components:
            sub_rule = str(comp["rule_type"])
            w_pct = Decimal(str(comp["weight_pct"]))
            s_val, s_status, s_trace = _eval_single_rule(
                sub_rule,
                comp,
                field_map=field_map,
                entries=inp.entries,
                tracking_mode=inp.tracking_mode,
            )
            if s_val is None:
                missing_count += 1
            else:
                active_num += s_val * w_pct
                active_w += w_pct
                if s_status == "partial":
                    any_partial = True
            sub_scores.append(
                {
                    "field_key": comp.get("field_key"),
                    "rule_type": sub_rule,
                    "weight_pct": f"{w_pct:.2f}",
                    "score": f"{s_val:.2f}" if s_val is not None else None,
                    "status": s_status,
                    "explanation": s_trace.get("explanation", ""),
                }
            )
        if active_w == ZERO:
            return TrackerScoreResult(
                tracker_id=inp.tracker_id,
                tracker_name=inp.tracker_name,
                weight=inp.weight,
                rule_type=rule_type,
                score=None,
                data_status="missing",
                inputs_snapshot_json={
                    **base_meta,
                    "sub_scores": sub_scores,
                    "explanation": "No composite sub-rule inputs logged.",
                },
            )
        final_score = q2(clamp(active_num / active_w, ZERO, TEN))
        status_out = "partial" if (missing_count > 0 or any_partial) else "logged"
        return TrackerScoreResult(
            tracker_id=inp.tracker_id,
            tracker_name=inp.tracker_name,
            weight=inp.weight,
            rule_type=rule_type,
            score=final_score,
            data_status=status_out,
            inputs_snapshot_json={
                **base_meta,
                "sub_scores": sub_scores,
                "active_weight_pct": f"{active_w:.2f}",
                "explanation": (
                    f"Composite ({len(components) - missing_count}/{len(components)} sub-rules) "
                    f"-> {final_score:.2f}/10"
                ),
            },
        )

    score_val, data_status, trace = _eval_single_rule(
        inp.rule_type,
        inp.scoring_config_json,
        field_map=field_map,
        entries=inp.entries,
        tracking_mode=inp.tracking_mode,
    )
    return TrackerScoreResult(
        tracker_id=inp.tracker_id,
        tracker_name=inp.tracker_name,
        weight=inp.weight,
        rule_type=rule_type,
        score=score_val,
        data_status=data_status,
        inputs_snapshot_json={**base_meta, **trace},
    )


def _compute_group_summaries(
    results: Sequence[TrackerScoreResult],
    id_key: str,
    name_key: str,
    fallback_name: str,
    min_coverage_pct: Decimal,
    missing_policy: str,
    include_partial: bool,
) -> list[GroupScoreSummary]:
    buckets: dict[tuple[str | None, str], list[TrackerScoreResult]] = defaultdict(list)
    for r in results:
        if r.weight <= ZERO:
            continue
        gid_raw = r.inputs_snapshot_json.get(id_key)
        gid = str(gid_raw) if gid_raw is not None else None
        gname = str(r.inputs_snapshot_json.get(name_key) or fallback_name)
        buckets[(gid, gname)].append(r)

    eligible_statuses = ("logged", "partial") if include_partial else ("logged",)
    summaries: list[GroupScoreSummary] = []
    for (gid, gname), items in sorted(buckets.items(), key=lambda x: x[0][1].lower()):
        sched = [r for r in items if r.data_status in ("logged", "partial", "missing")]
        active = [r for r in sched if r.data_status in eligible_statuses and r.score is not None]
        sched_w = sum((r.weight for r in sched), ZERO)
        active_w = sum((r.weight for r in active), ZERO)
        if sched_w == ZERO or active_w == ZERO:
            summaries.append(
                GroupScoreSummary(
                    group_id=gid,
                    group_name=gname,
                    score=None,
                    coverage_pct=ZERO,
                    active_count=len(active),
                    scheduled_count=len(sched),
                    is_valid=False,
                )
            )
            continue
        cov = q2((active_w / sched_w) * HUNDRED)
        is_valid = cov >= min_coverage_pct
        if not is_valid:
            g_score: Decimal | None = None
        elif missing_policy == "neutral_baseline":
            num = sum((r.score * r.weight for r in active if r.score is not None), ZERO) + sum(
                (
                    Decimal("5.00") * r.weight
                    for r in sched
                    if r.data_status not in eligible_statuses or r.score is None
                ),
                ZERO,
            )
            g_score = q2(clamp((num / (TEN * sched_w)) * HUNDRED, ZERO, HUNDRED))
        elif missing_policy == "zero_unlogged":
            num = sum((r.score * r.weight for r in active if r.score is not None), ZERO)
            g_score = q2(clamp((num / (TEN * sched_w)) * HUNDRED, ZERO, HUNDRED))
        else:
            num = sum((r.score * r.weight for r in active if r.score is not None), ZERO)
            g_score = q2(clamp((num / (TEN * active_w)) * HUNDRED, ZERO, HUNDRED))
        summaries.append(
            GroupScoreSummary(
                group_id=gid,
                group_name=gname,
                score=g_score,
                coverage_pct=cov,
                active_count=len(active),
                scheduled_count=len(sched),
                is_valid=is_valid,
            )
        )
    return summaries


def compute_consistency_index_14d(
    trailing_valid_scores: Sequence[Decimal],
    *,
    window_days: int = 14,
    min_valid_days: int = 5,
) -> Decimal | None:
    """Compute Consistency Index (SCORING.md §2.4) in exact Decimal."""
    n = len(trailing_valid_scores)
    if n < min_valid_days or window_days <= 0:
        return None
    mean = sum(trailing_valid_scores, ZERO) / Decimal(n)
    variance = sum(((s - mean) ** 2 for s in trailing_valid_scores), ZERO) / Decimal(n)
    sigma = variance.sqrt() if variance > ZERO else ZERO
    stability = max(ZERO, Decimal("1") - (sigma / Decimal("25")))
    raw = (
        Decimal("0.70") * (Decimal(n) / Decimal(window_days)) + Decimal("0.30") * stability
    ) * HUNDRED
    return q2(clamp(raw, ZERO, HUNDRED))


def compute_daily_score(
    *,
    record_date: date,
    formula_version: str,
    missing_policy: str,
    min_coverage_pct: Decimal,
    include_partial: bool,
    tracker_inputs: Sequence[TrackerDayInput],
    weight_overrides: Mapping[str, Decimal] | None = None,
) -> DailyScoreComputation:
    """Aggregate opted-in tracker evaluations into a deterministic DailyScoreComputation."""
    results: list[TrackerScoreResult] = []
    for raw_inp in tracker_inputs:
        eff_weight = raw_inp.weight
        if weight_overrides and str(raw_inp.tracker_id) in weight_overrides:
            eff_weight = weight_overrides[str(raw_inp.tracker_id)]
        inp = (
            TrackerDayInput(
                tracker_id=raw_inp.tracker_id,
                tracker_name=raw_inp.tracker_name,
                tracking_mode=raw_inp.tracking_mode,
                visibility=raw_inp.visibility,
                workspace_id=raw_inp.workspace_id,
                workspace_name=raw_inp.workspace_name,
                category_id=raw_inp.category_id,
                category_name=raw_inp.category_name,
                weight=eff_weight,
                rule_type=raw_inp.rule_type,
                scoring_config_json=raw_inp.scoring_config_json,
                fields=raw_inp.fields,
                is_scheduled=raw_inp.is_scheduled,
                is_exempt=raw_inp.is_exempt,
                entries=raw_inp.entries,
            )
            if eff_weight != raw_inp.weight
            else raw_inp
        )
        results.append(evaluate_tracker_day(inp))

    eligible_statuses = ("logged", "partial") if include_partial else ("logged",)
    scheduled_scored = [
        r for r in results if r.data_status in ("logged", "partial", "missing") and r.weight > ZERO
    ]
    active_scored = [
        r for r in scheduled_scored if r.data_status in eligible_statuses and r.score is not None
    ]
    partial_count = sum(1 for r in active_scored if r.data_status == "partial")

    scheduled_weight = sum((r.weight for r in scheduled_scored), ZERO)
    active_weight = sum((r.weight for r in active_scored), ZERO)

    if scheduled_weight == ZERO or active_weight == ZERO:
        coverage_pct = ZERO
        is_valid_day = False
        total_score: Decimal | None = None
    else:
        coverage_pct = q2(clamp((active_weight / scheduled_weight) * HUNDRED, ZERO, HUNDRED))
        is_valid_day = coverage_pct >= min_coverage_pct
        if not is_valid_day:
            total_score = None
        elif missing_policy == "neutral_baseline":
            weighted_sum = sum(
                (r.score * r.weight for r in active_scored if r.score is not None), ZERO
            ) + sum(
                (
                    Decimal("5.00") * r.weight
                    for r in scheduled_scored
                    if r.data_status not in eligible_statuses or r.score is None
                ),
                ZERO,
            )
            total_score = q2(
                clamp((weighted_sum / (TEN * scheduled_weight)) * HUNDRED, ZERO, HUNDRED)
            )
        elif missing_policy == "zero_unlogged":
            weighted_sum = sum(
                (r.score * r.weight for r in active_scored if r.score is not None), ZERO
            )
            total_score = q2(
                clamp((weighted_sum / (TEN * scheduled_weight)) * HUNDRED, ZERO, HUNDRED)
            )
        else:
            # normalize_active (OD-05 default)
            weighted_sum = sum(
                (r.score * r.weight for r in active_scored if r.score is not None), ZERO
            )
            total_score = q2(clamp((weighted_sum / (TEN * active_weight)) * HUNDRED, ZERO, HUNDRED))

    oq_items = [
        r
        for r in active_scored
        if r.inputs_snapshot_json.get("output_quality") is True and r.score is not None
    ]
    if oq_items:
        oq_w = sum((r.weight for r in oq_items), ZERO)
        oq_num = sum((r.score * r.weight for r in oq_items if r.score is not None), ZERO)
        output_quality_index: Decimal | None = (
            q2(clamp((oq_num / (TEN * oq_w)) * HUNDRED, ZERO, HUNDRED)) if oq_w > ZERO else None
        )
    else:
        output_quality_index = None

    ws_summaries = _compute_group_summaries(
        results,
        "workspace_id",
        "workspace_name",
        "Standalone",
        min_coverage_pct,
        missing_policy,
        include_partial,
    )
    cat_summaries = _compute_group_summaries(
        results,
        "category_id",
        "category_name",
        "Uncategorized",
        min_coverage_pct,
        missing_policy,
        include_partial,
    )

    config_snapshot: dict[str, Any] = {
        "formula_version": formula_version,
        "missing_policy": missing_policy,
        "min_coverage_pct": f"{min_coverage_pct:.2f}",
        "include_partial": include_partial,
        "partial_count": partial_count,
        "scheduled_weight": f"{scheduled_weight:.2f}",
        "active_weight": f"{active_weight:.2f}",
        "workspace_summaries": [
            {
                "group_id": g.group_id,
                "group_name": g.group_name,
                "score": f"{g.score:.2f}" if g.score is not None else None,
                "coverage_pct": f"{g.coverage_pct:.2f}",
                "active_count": g.active_count,
                "scheduled_count": g.scheduled_count,
                "is_valid": g.is_valid,
            }
            for g in ws_summaries
        ],
        "category_summaries": [
            {
                "group_id": g.group_id,
                "group_name": g.group_name,
                "score": f"{g.score:.2f}" if g.score is not None else None,
                "coverage_pct": f"{g.coverage_pct:.2f}",
                "active_count": g.active_count,
                "scheduled_count": g.scheduled_count,
                "is_valid": g.is_valid,
            }
            for g in cat_summaries
        ],
    }

    return DailyScoreComputation(
        record_date=record_date,
        formula_version=formula_version,
        total_score=total_score,
        coverage_pct=coverage_pct,
        min_coverage_pct_snapshot=min_coverage_pct,
        active_trackers_count=len(active_scored),
        scheduled_scored_count=len(scheduled_scored),
        is_valid_day=is_valid_day,
        output_quality_index=output_quality_index,
        missing_policy_used=missing_policy,
        tracker_results=results,
        workspace_summaries=ws_summaries,
        category_summaries=cat_summaries,
        config_snapshot_json=config_snapshot,
    )
