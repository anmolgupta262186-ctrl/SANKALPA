"""Deterministic daily summary computation & rebuild service (ARD-09, ARD-10, ARD-14, ARD-15)."""

import calendar as py_calendar
import uuid
from collections import defaultdict
from collections.abc import Sequence
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from fastapi import status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.timezones import local_today, utc_now
from app.models.daily_record import DailyRecord
from app.modules.calendar import repository
from app.modules.calendar.models import CalendarDayMark, TrackerDailySummary
from app.modules.calendar.schemas import (
    CalendarHeatmapDay,
    CalendarHeatmapRead,
    CalendarMonthDay,
    CalendarMonthRead,
    CalendarWeekCell,
    CalendarWeekDayHeader,
    CalendarWeekRead,
    CalendarWeekTrackerRow,
    DailySummaryRead,
    DayEntrySnippet,
    DayFlagsRead,
    DayFlagsUpdate,
    DayInspectorSummariesRead,
    DayMarkRead,
    HeatmapStats,
    RebuildRequest,
    RebuildResponse,
)
from app.modules.settings import repository as settings_repository
from app.modules.trackers.aggregation_engine import EntryRecord, compute_day_field_aggregates
from app.modules.trackers.models import Tracker, TrackerEntry, TrackerField
from app.modules.trackers.rating_engine import evaluate_rating
from app.modules.trackers.status_resolver import is_tracker_scheduled, resolve_day_status
from app.modules.trackers.validator import FieldSpec, extract_primary_values
from app.modules.workspaces.models import Workspace

MAX_REBUILD_DAYS = 400


def _field_to_spec(f: TrackerField) -> FieldSpec:
    return FieldSpec(
        field_key=f.field_key,
        label=f.label,
        field_type=f.field_type,
        unit=f.unit,
        is_required=f.is_required,
        is_primary_metric=f.is_primary_metric,
        aggregation_mode=f.aggregation_mode,
        validation_json=dict(f.validation_json or {}),
        is_archived=f.is_archived,
    )


def _mark_to_dict(mark: CalendarDayMark | None) -> dict[str, Any] | None:
    if mark is None:
        return None
    return {
        "status_key": mark.status_key,
        "status_kind": mark.status_kind,
        "status_label_snapshot": mark.status_label_snapshot,
        "color_token_snapshot": mark.color_token_snapshot,
    }


def _mark_to_read(mark: CalendarDayMark) -> DayMarkRead:
    return DayMarkRead(
        id=mark.id,
        user_id=mark.user_id,
        record_date=mark.record_date,
        scope_type=mark.scope_type,  # type: ignore[arg-type]
        tracker_id=mark.tracker_id,
        preset_id=mark.preset_id,
        status_key=mark.status_key,
        status_kind=mark.status_kind,  # type: ignore[arg-type]
        status_label_snapshot=mark.status_label_snapshot,
        color_token_snapshot=mark.color_token_snapshot,
        notes=mark.notes,
        created_at_utc=mark.created_at_utc,
        updated_at_utc=mark.updated_at_utc,
        version=mark.version,
    )


def _entry_to_snippet(entry: TrackerEntry) -> DayEntrySnippet:
    return DayEntrySnippet(
        id=entry.id,
        tracker_id=entry.tracker_id,
        record_date=entry.record_date,
        occurred_at_utc=entry.occurred_at_utc,
        values_json=dict(entry.values_json or {}),
        primary_numeric_value=entry.primary_numeric_value,
        primary_boolean_value=entry.primary_boolean_value,
        computed_status_key=entry.computed_status_key,
        status_override_key=entry.status_override_key,
        notes=entry.notes,
        source=entry.source,
        version=entry.version,
    )


def _summary_to_read(
    row: TrackerDailySummary,
    tracker: Tracker | None = None,
    entries: Sequence[TrackerEntry] | None = None,
) -> DailySummaryRead:
    return DailySummaryRead(
        id=row.id,
        user_id=row.user_id,
        tracker_id=row.tracker_id,
        tracker_name=tracker.name if tracker is not None else None,
        tracker_icon=tracker.icon if tracker is not None else None,
        tracker_color_token=tracker.color_token if tracker is not None else None,
        tracking_mode=tracker.tracking_mode if tracker is not None else None,
        record_date=row.record_date,
        is_scheduled=row.is_scheduled,
        is_exempt=row.is_exempt,
        entry_count=row.entry_count,
        aggregated_value=row.aggregated_value,
        field_aggregates_json=dict(row.field_aggregates_json or {}),
        target_value=row.target_value,
        completion_ratio=row.completion_ratio,
        status_key=row.status_key,
        status_label_snapshot=row.status_label_snapshot,
        status_kind=row.status_kind,  # type: ignore[arg-type]
        status_source=row.status_source,
        status_color_token=row.status_color_token,
        computed_rating=row.computed_rating,
        rating_scale_max=row.rating_scale_max,
        rating_explanation_json=row.rating_explanation_json,
        updated_at_utc=row.updated_at_utc,
        entries=[_entry_to_snippet(e) for e in (entries or [])],
    )


def get_user_calendar_context(db: Session, user_id: uuid.UUID) -> tuple[str, int, date]:
    """Return (iana_timezone, week_start_day, local_today) for a user."""
    settings_row = settings_repository.get_by_user_id(db, user_id)
    tz = settings_row.timezone if settings_row is not None else "Asia/Kolkata"
    week_start_day = settings_row.week_start_day if settings_row is not None else 1
    return tz, week_start_day, local_today(tz)


def compute_heatmap_intensity(
    *,
    status_kind: str,
    logged_count: int,
    scheduled_count: int,
    entry_count: int,
    completion_ratio: Decimal | None = None,
) -> int:
    """Compute honest 0..4 heatmap intensity without conflating unlogged with missed."""
    if status_kind == "unlogged":
        return 0
    if status_kind in ("neutral", "missed"):
        return 1
    if status_kind == "partial":
        return 2
    # status_kind == 'complete'
    if scheduled_count > 1:
        return 4 if logged_count >= scheduled_count else 3
    if completion_ratio is not None:
        return 4 if completion_ratio >= Decimal("1.0000") else 3
    return 4 if entry_count >= 2 else 3


def resolve_overall_day_state(
    *,
    day_sums: Sequence[TrackerDailySummary],
    mark: CalendarDayMark | None,
    flag: DailyRecord | None,
    scheduled_count: int,
) -> dict[str, Any]:
    """Single source of truth for overall day resolution (Month, Heatmap, Dashboard)."""
    logged_cnt = sum(1 for s in day_sums if s.entry_count > 0)
    total_entries = sum(s.entry_count for s in day_sums)
    is_rest = bool(flag and flag.is_rest_day)
    is_travel = bool(flag and flag.is_sick_or_travel_day)

    if mark is not None:
        status_key = mark.status_key
        status_label = mark.status_label_snapshot
        status_kind = mark.status_kind
        status_source = "manual_mark"
        status_color = mark.color_token_snapshot
    elif is_rest or is_travel:
        status_key = "neutral"
        status_label = "Rest / Travel"
        status_kind = "neutral"
        status_source = "exemption"
        status_color = "#475569"
    elif logged_cnt > 0:
        kinds = {s.status_kind for s in day_sums if s.entry_count > 0}
        if kinds == {"complete"}:
            status_key, status_label, status_kind, status_color = (
                "complete",
                "On Track",
                "complete",
                "#10b981",
            )
        elif kinds == {"missed"}:
            status_key, status_label, status_kind, status_color = (
                "missed",
                "Missed",
                "missed",
                "#f43f5e",
            )
        else:
            status_key, status_label, status_kind, status_color = (
                "partial",
                "Partial",
                "partial",
                "#f59e0b",
            )
        status_source = "entry"
    else:
        status_key = "unlogged"
        status_label = "Unlogged"
        status_kind = "unlogged"
        status_source = "unlogged"
        status_color = "#1F2631"

    intensity = compute_heatmap_intensity(
        status_kind=status_kind,
        logged_count=logged_cnt,
        scheduled_count=scheduled_count,
        entry_count=total_entries,
    )
    return {
        "status_key": status_key,
        "status_label": status_label,
        "status_kind": status_kind,
        "status_source": status_source,
        "status_color_token": status_color,
        "intensity": intensity,
        "entry_count": total_entries,
        "logged_tracker_count": logged_cnt,
        "scheduled_tracker_count": scheduled_count,
        "has_manual_mark": mark is not None,
        "has_notes": bool(mark and mark.notes),
        "is_rest_day": is_rest,
        "is_sick_or_travel_day": is_travel,
        "zero_spend_confirmed": bool(flag and flag.zero_spend_confirmed),
    }


def resolve_tracker_day_state(
    *,
    summary: TrackerDailySummary | None,
    mark: CalendarDayMark | None,
    flag: DailyRecord | None,
    is_scheduled: bool,
) -> dict[str, Any]:
    """Single source of truth for per-tracker day resolution (Month, Heatmap, Week)."""
    is_rest = bool(flag and flag.is_rest_day)
    is_travel = bool(flag and flag.is_sick_or_travel_day)
    is_exempt = is_rest or is_travel
    rating_s: str | None = None
    rating_max_s: str | None = None
    agg_s: str | None = None
    comp_ratio: Decimal | None = None

    if summary is not None:
        status_key = summary.status_key
        status_label = summary.status_label_snapshot
        status_kind = summary.status_kind
        status_source = summary.status_source
        status_color = summary.status_color_token
        entry_cnt = summary.entry_count
        rating_s = f"{summary.computed_rating:.2f}" if summary.computed_rating is not None else None
        rating_max_s = (
            f"{summary.rating_scale_max:.2f}" if summary.rating_scale_max is not None else None
        )
        agg_s = f"{summary.aggregated_value:f}" if summary.aggregated_value is not None else None
        comp_ratio = summary.completion_ratio
        is_exempt = summary.is_exempt or is_exempt
    elif mark is not None:
        status_key = mark.status_key
        status_label = mark.status_label_snapshot
        status_kind = mark.status_kind
        status_source = "manual_mark"
        status_color = mark.color_token_snapshot
        entry_cnt = 0
    elif is_exempt:
        status_key = "neutral"
        status_label = "Rest / Neutral"
        status_kind = "neutral"
        status_source = "exemption"
        status_color = "#475569"
        entry_cnt = 0
    else:
        status_key = "unlogged"
        status_label = "Unlogged"
        status_kind = "unlogged"
        status_source = "unlogged"
        status_color = "#1F2631"
        entry_cnt = 0

    intensity = compute_heatmap_intensity(
        status_kind=status_kind,
        logged_count=1 if entry_cnt > 0 else 0,
        scheduled_count=1 if is_scheduled else 0,
        entry_count=entry_cnt,
        completion_ratio=comp_ratio,
    )
    return {
        "status_key": status_key,
        "status_label": status_label,
        "status_kind": status_kind,
        "status_source": status_source,
        "status_color_token": status_color,
        "intensity": intensity,
        "entry_count": entry_cnt,
        "aggregated_value": agg_s,
        "logged_tracker_count": 1 if entry_cnt > 0 else 0,
        "scheduled_tracker_count": 1 if is_scheduled else 0,
        "has_manual_mark": mark is not None,
        "has_notes": bool(mark and mark.notes),
        "is_rest_day": is_rest,
        "is_sick_or_travel_day": is_travel,
        "is_exempt": is_exempt,
        "zero_spend_confirmed": bool(flag and flag.zero_spend_confirmed),
        "computed_rating": rating_s,
        "rating_scale_max": rating_max_s,
    }


def _compute_available_years(
    min_year: int | None, max_year: int | None, today_year: int
) -> list[int]:
    years = {today_year, today_year - 1}
    if min_year is not None and max_year is not None:
        lo = max(2000, min_year)
        hi = min(2100, max_year)
        for y in range(lo, hi + 1):
            years.add(y)
    return sorted(years, reverse=True)


def _compute_heatmap_stats(days: Sequence[CalendarHeatmapDay]) -> HeatmapStats:
    active_days = 0
    complete_days = 0
    partial_days = 0
    missed_days = 0
    exempt_days = 0
    manual_mark_days = 0
    unlogged_days = 0
    total_entries = 0
    for d in days:
        total_entries += d.entry_count
        if d.has_manual_mark:
            manual_mark_days += 1
        if d.entry_count > 0 or d.has_manual_mark:
            active_days += 1
        if d.status_kind == "complete":
            complete_days += 1
        elif d.status_kind == "partial":
            partial_days += 1
        elif d.status_kind == "missed":
            missed_days += 1
        elif d.status_kind == "neutral":
            exempt_days += 1
        else:
            unlogged_days += 1
    return HeatmapStats(
        active_days=active_days,
        complete_days=complete_days,
        partial_days=partial_days,
        missed_days=missed_days,
        exempt_days=exempt_days,
        manual_mark_days=manual_mark_days,
        unlogged_days=unlogged_days,
        total_entries=total_entries,
    )


def _build_summary_values(
    *,
    tracker: Tracker,
    fields: Sequence[FieldSpec],
    entries: Sequence[TrackerEntry],
    record_date: date,
    daily_record: DailyRecord | None,
    manual_mark: CalendarDayMark | None,
) -> dict[str, Any]:
    """Pure deterministic calculation for a single (tracker, record_date) summary row."""
    scheduled = is_tracker_scheduled(tracker.schedule_json, record_date)
    exempt = bool(
        daily_record is not None
        and (daily_record.is_rest_day or daily_record.is_sick_or_travel_day)
    )
    entry_records = [
        EntryRecord(
            record_date=e.record_date,
            values_json=e.values_json,
            primary_boolean_value=e.primary_boolean_value,
            occurred_at_sort=e.occurred_at_utc.isoformat(),
        )
        for e in entries
    ]
    field_aggregates, primary_agg = compute_day_field_aggregates(
        entry_records,
        fields,
        tracking_mode=tracker.tracking_mode,
    )
    entry_count = len(entries)
    entries_achieved: list[bool] = [
        bool(e.primary_boolean_value) for e in entries if e.primary_boolean_value is not None
    ]
    latest_override = next(
        (e.status_override_key for e in reversed(entries) if e.status_override_key),
        None,
    )

    completion_hint: Decimal | None = None
    if entries and tracker.tracking_mode == "manual_input":
        ratios = [e.completion_ratio for e in entries if e.completion_ratio is not None]
        if ratios:
            completion_hint = ratios[-1]

    # Compute optional per-tracker rating (ARD-09 — decoupled from scoring_enabled)
    computed_rating: Decimal | None = None
    rating_scale_max: Decimal | None = None
    rating_explanation: dict[str, Any] | None = None
    rating_status_kind_hint: str | None = None
    if tracker.rating_enabled and tracker.rating_config_json:
        r_cfg = tracker.rating_config_json
        r_field_key = str(r_cfg.get("field_key", ""))
        r_spec = next((f for f in fields if not f.is_archived and f.field_key == r_field_key), None)
        r_input: Any = None
        r_unit: str | None = r_spec.unit if r_spec is not None else None
        ach_count: int | None = None

        if entry_count > 0 and not exempt:
            if tracker.tracking_mode == "yes_no":
                if entries_achieved:
                    ach_count = sum(1 for x in entries_achieved if x)
                    r_input = entries_achieved[-1]
            elif r_field_key in field_aggregates:
                stat = field_aggregates[r_field_key]
                if stat.get("value") is not None:
                    r_input = stat["value"]
            elif entries:
                r_input = entries[-1].values_json.get(r_field_key)
                if r_input is None:
                    # Try extract primary checklist
                    _pn, _pb, _cr = extract_primary_values(fields, entries[-1].values_json)
                    if r_spec and r_spec.field_type == "checklist":
                        r_input = entries[-1].values_json.get(r_field_key)

        rating_res = evaluate_rating(
            r_cfg,
            input_value=r_input,
            unit=r_unit,
            entry_count=entry_count,
            is_exempt=exempt,
            achieved_count=ach_count
            if (tracker.tracking_mode == "yes_no" and entry_count > 1)
            else None,
        )
        computed_rating = rating_res.computed_rating
        rating_scale_max = rating_res.rating_scale_max
        rating_explanation = rating_res.explanation
        matched_tier = rating_explanation.get("matched_tier")
        if isinstance(matched_tier, dict):
            # Look up optional status_kind from original rule config
            for t in r_cfg.get("tiers", []):
                if t.get("label") == matched_tier.get("label") and t.get("status_kind"):
                    rating_status_kind_hint = str(t["status_kind"])
                    break

    resolved = resolve_day_status(
        tracking_mode=tracker.tracking_mode,
        status_config_json=tracker.status_config_json or {},
        target_config_json=tracker.target_config_json,
        is_scheduled=scheduled,
        is_exempt=exempt,
        entry_count=entry_count,
        entries_achieved=entries_achieved,
        latest_status_override=latest_override,
        manual_mark=_mark_to_dict(manual_mark),
        aggregated_value=primary_agg,
        completion_ratio_hint=completion_hint,
        rating_status_kind_hint=rating_status_kind_hint,
    )

    return {
        "is_scheduled": scheduled,
        "is_exempt": exempt,
        "entry_count": entry_count,
        "aggregated_value": primary_agg if entry_count > 0 else None,
        "field_aggregates_json": field_aggregates if entry_count > 0 else {},
        "target_value": resolved.target_value,
        "completion_ratio": resolved.completion_ratio
        if (entry_count > 0 or manual_mark is not None)
        else None,
        "status_key": resolved.status_key,
        "status_label_snapshot": resolved.status_label_snapshot,
        "status_kind": resolved.status_kind,
        "status_source": resolved.status_source,
        "status_color_token": resolved.status_color_token,
        "computed_rating": computed_rating,
        "rating_scale_max": rating_scale_max,
        "rating_explanation_json": rating_explanation,
    }


def recompute_daily_summary(
    db: Session,
    user_id: uuid.UUID,
    tracker_id: uuid.UUID,
    record_date: date,
    *,
    commit: bool = False,
) -> TrackerDailySummary | None:
    """Recompute and upsert one TrackerDailySummary row inside the active transaction."""
    tracker = db.scalar(select(Tracker).where(Tracker.user_id == user_id, Tracker.id == tracker_id))
    if tracker is None:
        return None
    fields = [
        _field_to_spec(f) for f in repository.list_fields_for_trackers(db, user_id, [tracker_id])
    ]
    entries = repository.list_entries_for_rebuild(
        db,
        user_id,
        record_date,
        record_date,
        tracker_id=tracker_id,
    )
    daily_record = repository.get_daily_record(db, user_id, record_date)
    manual_mark = repository.get_tracker_mark(db, user_id, tracker_id, record_date)

    vals = _build_summary_values(
        tracker=tracker,
        fields=fields,
        entries=entries,
        record_date=record_date,
        daily_record=daily_record,
        manual_mark=manual_mark,
    )
    existing = repository.get_summary(db, user_id, tracker_id, record_date)
    now = utc_now()
    if existing is None:
        existing = TrackerDailySummary(
            id=uuid.uuid4(),
            user_id=user_id,
            tracker_id=tracker_id,
            record_date=record_date,
            updated_at_utc=now,
            **vals,
        )
        db.add(existing)
    else:
        for k, v in vals.items():
            setattr(existing, k, v)
        existing.updated_at_utc = now

    if commit:
        db.commit()
        db.refresh(existing)
    else:
        db.flush()
    return existing


def rebuild_tracker_summaries(
    db: Session,
    user_id: uuid.UUID,
    payload: RebuildRequest,
) -> RebuildResponse:
    """Delete and deterministically rebuild summaries over [from_date, to_date] (<= 400 days)."""
    if payload.from_date > payload.to_date:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message="from_date must be <= to_date.",
        )
    if (payload.to_date - payload.from_date).days + 1 > MAX_REBUILD_DAYS:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message=f"Rebuild window cannot exceed {MAX_REBUILD_DAYS} days.",
        )

    if payload.tracker_id is not None:
        target_trackers = list(
            db.scalars(
                select(Tracker).where(
                    Tracker.user_id == user_id,
                    Tracker.id == payload.tracker_id,
                )
            ).all()
        )
        if not target_trackers:
            raise AppError(
                status_code=status.HTTP_404_NOT_FOUND,
                code="TRACKER_NOT_FOUND",
                message="Tracker not found.",
            )
    else:
        target_trackers = list(db.scalars(select(Tracker).where(Tracker.user_id == user_id)).all())

    tracker_ids = [t.id for t in target_trackers]
    fields_by_tracker: dict[uuid.UUID, list[FieldSpec]] = defaultdict(list)
    for f in repository.list_fields_for_trackers(db, user_id, tracker_ids):
        fields_by_tracker[f.tracker_id].append(_field_to_spec(f))

    entries_by_key: dict[tuple[uuid.UUID, date], list[TrackerEntry]] = defaultdict(list)
    for e in repository.list_entries_for_rebuild(
        db,
        user_id,
        payload.from_date,
        payload.to_date,
        tracker_id=payload.tracker_id,
    ):
        entries_by_key[(e.tracker_id, e.record_date)].append(e)

    marks_by_key: dict[tuple[uuid.UUID, date], CalendarDayMark] = {}
    for m in repository.list_marks_in_range(
        db,
        user_id,
        scope_type="tracker",
        tracker_id=payload.tracker_id,
        from_date=payload.from_date,
        to_date=payload.to_date,
        exclude_private=False,
    ):
        if m.tracker_id is not None:
            marks_by_key[(m.tracker_id, m.record_date)] = m

    flags_by_date: dict[date, DailyRecord] = {
        r.record_date: r
        for r in repository.list_daily_records_in_range(
            db, user_id, payload.from_date, payload.to_date
        )
    }

    # Wipe stale rows in range inside the same transaction
    repository.delete_summaries_in_range(
        db,
        user_id,
        payload.from_date,
        payload.to_date,
        tracker_id=payload.tracker_id,
    )
    db.flush()

    now = utc_now()
    rebuilt_count = 0
    for tracker in target_trackers:
        candidate_dates: set[date] = {d for (tid, d) in entries_by_key if tid == tracker.id} | {
            d for (tid, d) in marks_by_key if tid == tracker.id
        }
        for d, dr in flags_by_date.items():
            if dr.is_rest_day or dr.is_sick_or_travel_day:
                candidate_dates.add(d)

        specs = fields_by_tracker.get(tracker.id, [])
        for rec_date in sorted(candidate_dates):
            vals = _build_summary_values(
                tracker=tracker,
                fields=specs,
                entries=entries_by_key.get((tracker.id, rec_date), []),
                record_date=rec_date,
                daily_record=flags_by_date.get(rec_date),
                manual_mark=marks_by_key.get((tracker.id, rec_date)),
            )
            db.add(
                TrackerDailySummary(
                    id=uuid.uuid4(),
                    user_id=user_id,
                    tracker_id=tracker.id,
                    record_date=rec_date,
                    updated_at_utc=now,
                    **vals,
                )
            )
            rebuilt_count += 1

    db.commit()
    return RebuildResponse(
        from_date=payload.from_date,
        to_date=payload.to_date,
        tracker_count=len(target_trackers),
        rebuilt_rows=rebuilt_count,
    )


def update_day_flags(
    db: Session,
    user_id: uuid.UUID,
    record_date: date,
    payload: DayFlagsUpdate,
) -> DayFlagsRead:
    settings_row = settings_repository.get_by_user_id(db, user_id)
    tz = settings_row.timezone if settings_row is not None else "Asia/Kolkata"
    row = repository.get_daily_record(db, user_id, record_date)
    now = utc_now()
    if row is None:
        row = DailyRecord(
            id=uuid.uuid4(),
            user_id=user_id,
            record_date=record_date,
            day_timezone=tz,
            is_rest_day=payload.is_rest_day,
            is_sick_or_travel_day=payload.is_sick_or_travel_day,
            zero_spend_confirmed=payload.zero_spend_confirmed,
            created_at_utc=now,
            updated_at_utc=now,
            version=1,
        )
        db.add(row)
        db.flush()
    else:
        row.is_rest_day = payload.is_rest_day
        row.is_sick_or_travel_day = payload.is_sick_or_travel_day
        row.zero_spend_confirmed = payload.zero_spend_confirmed
        row.version += 1
        row.updated_at_utc = now
        db.flush()

    # Recompute existing tracker summaries for this date
    active_trackers = db.scalars(
        select(Tracker).where(Tracker.user_id == user_id, Tracker.is_archived.is_(False))
    ).all()
    for t in active_trackers:
        existing_summary = repository.get_summary(db, user_id, t.id, record_date)
        if existing_summary is not None or payload.is_rest_day or payload.is_sick_or_travel_day:
            recompute_daily_summary(db, user_id, t.id, record_date, commit=False)

    from app.modules.scoring import service as scoring_service

    scoring_service.on_day_flags_changed(db, user_id, record_date)
    db.commit()
    db.refresh(row)
    return DayFlagsRead(
        record_date=row.record_date,
        day_timezone=row.day_timezone,
        is_rest_day=row.is_rest_day,
        is_sick_or_travel_day=row.is_sick_or_travel_day,
        zero_spend_confirmed=row.zero_spend_confirmed,
        version=row.version,
    )


def get_day_inspector_summaries(
    db: Session,
    user_id: uuid.UUID,
    record_date: date,
    *,
    include_entries: bool = False,
) -> DayInspectorSummariesRead:
    """Return day flags, overall manual mark, and standard-only tracker summaries (ARD-11)."""
    flags_row = repository.get_daily_record(db, user_id, record_date)
    flags = (
        DayFlagsRead(
            record_date=flags_row.record_date,
            day_timezone=flags_row.day_timezone,
            is_rest_day=flags_row.is_rest_day,
            is_sick_or_travel_day=flags_row.is_sick_or_travel_day,
            zero_spend_confirmed=flags_row.zero_spend_confirmed,
            version=flags_row.version,
        )
        if flags_row is not None
        else None
    )
    overall_mark_row = repository.get_overall_mark(db, user_id, record_date)
    pairs = repository.list_summaries_for_date(db, user_id, record_date, exclude_private=True)
    entries_by_tracker: dict[uuid.UUID, list[TrackerEntry]] = defaultdict(list)
    if include_entries and pairs:
        std_ids = [t.id for _s, t in pairs]
        for entry in repository.list_entries_for_date(db, user_id, record_date, std_ids):
            entries_by_tracker[entry.tracker_id].append(entry)
    return DayInspectorSummariesRead(
        record_date=record_date,
        flags=flags,
        overall_mark=_mark_to_read(overall_mark_row) if overall_mark_row is not None else None,
        summaries=[
            _summary_to_read(s, t, entries_by_tracker.get(t.id) if include_entries else None)
            for s, t in pairs
        ],
    )


def get_overall_month(
    db: Session,
    user_id: uuid.UUID,
    year: int,
    month: int,
) -> CalendarMonthRead:
    """Monthly overall calendar excluding private trackers (ARD-10, ARD-11)."""
    tz, week_start_day, today = get_user_calendar_context(db, user_id)
    _, num_days = py_calendar.monthrange(year, month)
    from_date = date(year, month, 1)
    to_date = date(year, month, num_days)

    std_trackers = list(
        db.scalars(
            select(Tracker).where(
                Tracker.user_id == user_id,
                Tracker.visibility == "standard",
                Tracker.show_in_calendar.is_(True),
                Tracker.is_archived.is_(False),
            )
        ).all()
    )
    summaries = repository.list_summaries_in_range(
        db, user_id, from_date, to_date, exclude_private=True
    )
    summaries_by_date: dict[date, list[TrackerDailySummary]] = defaultdict(list)
    for s in summaries:
        summaries_by_date[s.record_date].append(s)

    marks_by_date: dict[date, CalendarDayMark] = {
        m.record_date: m
        for m in repository.list_marks_in_range(
            db,
            user_id,
            scope_type="overall",
            from_date=from_date,
            to_date=to_date,
            exclude_private=True,
        )
    }
    flags_by_date: dict[date, DailyRecord] = {
        r.record_date: r
        for r in repository.list_daily_records_in_range(db, user_id, from_date, to_date)
    }

    days: list[CalendarMonthDay] = []
    for day_num in range(1, num_days + 1):
        d = date(year, month, day_num)
        day_sums = summaries_by_date.get(d, [])
        sched_cnt = sum(1 for t in std_trackers if is_tracker_scheduled(t.schedule_json, d))
        mark = marks_by_date.get(d)
        flag = flags_by_date.get(d)
        st = resolve_overall_day_state(
            day_sums=day_sums,
            mark=mark,
            flag=flag,
            scheduled_count=sched_cnt,
        )

        days.append(
            CalendarMonthDay(
                record_date=d,
                status_key=st["status_key"],
                status_label=st["status_label"],
                status_kind=st["status_kind"],
                status_source=st["status_source"],
                status_color_token=st["status_color_token"],
                entry_count=st["entry_count"],
                logged_tracker_count=st["logged_tracker_count"],
                scheduled_tracker_count=st["scheduled_tracker_count"],
                has_manual_mark=st["has_manual_mark"],
                has_notes=st["has_notes"],
                is_rest_day=st["is_rest_day"],
                is_sick_or_travel_day=st["is_sick_or_travel_day"],
                zero_spend_confirmed=st["zero_spend_confirmed"],
                manual_mark=_mark_to_read(mark) if mark is not None else None,
            )
        )

    return CalendarMonthRead(
        year=year,
        month=month,
        scope="overall",
        tracker_id=None,
        today=today,
        timezone=tz,
        week_start_day=week_start_day,
        days=days,
    )


def get_tracker_month(
    db: Session,
    user_id: uuid.UUID,
    tracker_id: uuid.UUID,
    year: int,
    month: int,
) -> CalendarMonthRead:
    """Dedicated per-tracker monthly calendar (supports private trackers for owner, ARD-11)."""
    tracker = db.scalar(select(Tracker).where(Tracker.user_id == user_id, Tracker.id == tracker_id))
    if tracker is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="TRACKER_NOT_FOUND",
            message="Tracker not found.",
        )

    tz, week_start_day, today = get_user_calendar_context(db, user_id)
    _, num_days = py_calendar.monthrange(year, month)
    from_date = date(year, month, 1)
    to_date = date(year, month, num_days)

    summaries_by_date: dict[date, TrackerDailySummary] = {
        s.record_date: s
        for s in repository.list_summaries_in_range(
            db, user_id, from_date, to_date, tracker_id=tracker_id, exclude_private=False
        )
    }
    marks_by_date: dict[date, CalendarDayMark] = {
        m.record_date: m
        for m in repository.list_marks_in_range(
            db,
            user_id,
            scope_type="tracker",
            tracker_id=tracker_id,
            from_date=from_date,
            to_date=to_date,
            exclude_private=False,
        )
    }
    flags_by_date: dict[date, DailyRecord] = {
        r.record_date: r
        for r in repository.list_daily_records_in_range(db, user_id, from_date, to_date)
    }

    days: list[CalendarMonthDay] = []
    for day_num in range(1, num_days + 1):
        d = date(year, month, day_num)
        mark = marks_by_date.get(d)
        st = resolve_tracker_day_state(
            summary=summaries_by_date.get(d),
            mark=mark,
            flag=flags_by_date.get(d),
            is_scheduled=is_tracker_scheduled(tracker.schedule_json, d),
        )

        days.append(
            CalendarMonthDay(
                record_date=d,
                status_key=st["status_key"],
                status_label=st["status_label"],
                status_kind=st["status_kind"],
                status_source=st["status_source"],
                status_color_token=st["status_color_token"],
                entry_count=st["entry_count"],
                aggregated_value=st["aggregated_value"],
                logged_tracker_count=st["logged_tracker_count"],
                scheduled_tracker_count=st["scheduled_tracker_count"],
                has_manual_mark=st["has_manual_mark"],
                has_notes=st["has_notes"],
                is_rest_day=st["is_rest_day"],
                is_sick_or_travel_day=st["is_sick_or_travel_day"],
                zero_spend_confirmed=st["zero_spend_confirmed"],
                manual_mark=_mark_to_read(mark) if mark is not None else None,
                computed_rating=st["computed_rating"],
                rating_scale_max=st["rating_scale_max"],
            )
        )

    return CalendarMonthRead(
        year=year,
        month=month,
        scope="tracker",
        tracker_id=tracker_id,
        today=today,
        timezone=tz,
        week_start_day=week_start_day,
        days=days,
    )


def get_overall_heatmap(
    db: Session,
    user_id: uuid.UUID,
    year: int | None = None,
    tracker_id: uuid.UUID | None = None,
) -> CalendarHeatmapRead:
    """Yearly GitHub-style heatmap. Strictly blocks private trackers on overall endpoint."""
    if tracker_id is not None:
        tracker = db.scalar(
            select(Tracker).where(Tracker.user_id == user_id, Tracker.id == tracker_id)
        )
        if tracker is None:
            raise AppError(
                status_code=status.HTTP_404_NOT_FOUND,
                code="TRACKER_NOT_FOUND",
                message="Tracker not found.",
            )
        if tracker.visibility == "private":
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="PRIVATE_TRACKER_DISALLOWED_IN_OVERALL_CALENDAR",
                message=(
                    "Private trackers are excluded from the Overall Calendar. "
                    "Use the dedicated per-tracker calendar view instead."
                ),
            )
        return get_tracker_heatmap(db, user_id, tracker_id, year)

    tz, week_start_day, today = get_user_calendar_context(db, user_id)
    target_year = year if year is not None else today.year
    from_date = date(target_year, 1, 1)
    to_date = date(target_year, 12, 31)
    is_leap = py_calendar.isleap(target_year)

    std_trackers = list(
        db.scalars(
            select(Tracker).where(
                Tracker.user_id == user_id,
                Tracker.visibility == "standard",
                Tracker.show_in_calendar.is_(True),
                Tracker.is_archived.is_(False),
            )
        ).all()
    )
    summaries_by_date: dict[date, list[TrackerDailySummary]] = defaultdict(list)
    for s in repository.list_summaries_in_range(
        db, user_id, from_date, to_date, exclude_private=True
    ):
        summaries_by_date[s.record_date].append(s)

    marks_by_date: dict[date, CalendarDayMark] = {
        m.record_date: m
        for m in repository.list_marks_in_range(
            db,
            user_id,
            scope_type="overall",
            from_date=from_date,
            to_date=to_date,
            exclude_private=True,
        )
    }
    flags_by_date: dict[date, DailyRecord] = {
        r.record_date: r
        for r in repository.list_daily_records_in_range(db, user_id, from_date, to_date)
    }

    min_y, max_y = repository.get_activity_year_bounds(db, user_id, exclude_private=True)
    available_years = _compute_available_years(min_y, max_y, today.year)
    if target_year not in available_years:
        available_years = sorted({*available_years, target_year}, reverse=True)

    # Precompute schedule lookup per weekday (0..6) to avoid repeating JSON parsing 366xN times
    sched_by_weekday = [
        sum(1 for t in std_trackers if is_tracker_scheduled(t.schedule_json, date(2024, 1, 1 + wd)))
        for wd in range(7)
    ]

    days: list[CalendarHeatmapDay] = []
    cur = from_date
    while cur <= to_date:
        st = resolve_overall_day_state(
            day_sums=summaries_by_date.get(cur, ()),
            mark=marks_by_date.get(cur),
            flag=flags_by_date.get(cur),
            scheduled_count=sched_by_weekday[cur.weekday()],
        )
        days.append(
            CalendarHeatmapDay(
                record_date=cur,
                status_key=st["status_key"],
                status_label=st["status_label"],
                status_kind=st["status_kind"],
                status_source=st["status_source"],
                status_color_token=st["status_color_token"],
                intensity=st["intensity"],
                entry_count=st["entry_count"],
                logged_tracker_count=st["logged_tracker_count"],
                scheduled_tracker_count=st["scheduled_tracker_count"],
                has_manual_mark=st["has_manual_mark"],
                has_notes=st["has_notes"],
                is_rest_day=st["is_rest_day"],
                is_sick_or_travel_day=st["is_sick_or_travel_day"],
            )
        )
        cur += timedelta(days=1)

    return CalendarHeatmapRead(
        year=target_year,
        is_leap_year=is_leap,
        total_days=len(days),
        week_start_day=week_start_day,
        timezone=tz,
        today=today,
        scope="overall",
        tracker_id=None,
        tracker_name=None,
        available_years=available_years,
        stats=_compute_heatmap_stats(days),
        days=days,
    )


def get_tracker_heatmap(
    db: Session,
    user_id: uuid.UUID,
    tracker_id: uuid.UUID,
    year: int | None = None,
) -> CalendarHeatmapRead:
    """Dedicated per-tracker yearly heatmap (supports private trackers for owner only, ARD-11)."""
    tracker = db.scalar(select(Tracker).where(Tracker.user_id == user_id, Tracker.id == tracker_id))
    if tracker is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="TRACKER_NOT_FOUND",
            message="Tracker not found.",
        )

    tz, week_start_day, today = get_user_calendar_context(db, user_id)
    target_year = year if year is not None else today.year
    from_date = date(target_year, 1, 1)
    to_date = date(target_year, 12, 31)
    is_leap = py_calendar.isleap(target_year)

    summaries_by_date: dict[date, TrackerDailySummary] = {
        s.record_date: s
        for s in repository.list_summaries_in_range(
            db, user_id, from_date, to_date, tracker_id=tracker_id, exclude_private=False
        )
    }
    marks_by_date: dict[date, CalendarDayMark] = {
        m.record_date: m
        for m in repository.list_marks_in_range(
            db,
            user_id,
            scope_type="tracker",
            tracker_id=tracker_id,
            from_date=from_date,
            to_date=to_date,
            exclude_private=False,
        )
    }
    flags_by_date: dict[date, DailyRecord] = {
        r.record_date: r
        for r in repository.list_daily_records_in_range(db, user_id, from_date, to_date)
    }

    min_y, max_y = repository.get_activity_year_bounds(
        db, user_id, tracker_id=tracker_id, exclude_private=False
    )
    available_years = _compute_available_years(min_y, max_y, today.year)
    if target_year not in available_years:
        available_years = sorted({*available_years, target_year}, reverse=True)

    sched_by_weekday = [
        is_tracker_scheduled(tracker.schedule_json, date(2024, 1, 1 + wd)) for wd in range(7)
    ]

    days: list[CalendarHeatmapDay] = []
    cur = from_date
    while cur <= to_date:
        st = resolve_tracker_day_state(
            summary=summaries_by_date.get(cur),
            mark=marks_by_date.get(cur),
            flag=flags_by_date.get(cur),
            is_scheduled=sched_by_weekday[cur.weekday()],
        )
        days.append(
            CalendarHeatmapDay(
                record_date=cur,
                status_key=st["status_key"],
                status_label=st["status_label"],
                status_kind=st["status_kind"],
                status_source=st["status_source"],
                status_color_token=st["status_color_token"],
                intensity=st["intensity"],
                entry_count=st["entry_count"],
                logged_tracker_count=st["logged_tracker_count"],
                scheduled_tracker_count=st["scheduled_tracker_count"],
                has_manual_mark=st["has_manual_mark"],
                has_notes=st["has_notes"],
                is_rest_day=st["is_rest_day"],
                is_sick_or_travel_day=st["is_sick_or_travel_day"],
                computed_rating=st["computed_rating"],
                rating_scale_max=st["rating_scale_max"],
            )
        )
        cur += timedelta(days=1)

    return CalendarHeatmapRead(
        year=target_year,
        is_leap_year=is_leap,
        total_days=len(days),
        week_start_day=week_start_day,
        timezone=tz,
        today=today,
        scope="tracker",
        tracker_id=tracker.id,
        tracker_name=tracker.name,
        available_years=available_years,
        stats=_compute_heatmap_stats(days),
        days=days,
    )


def get_week_matrix(
    db: Session,
    user_id: uuid.UUID,
    anchor_date: date | None = None,
    *,
    include_archived: bool = False,
) -> CalendarWeekRead:
    """Monday..Sunday tracking matrix strictly excluding private trackers (ARD-11)."""
    tz, _week_start_day, today = get_user_calendar_context(db, user_id)
    ref = anchor_date if anchor_date is not None else today
    start_date = ref - timedelta(days=ref.weekday())  # Monday
    end_date = start_date + timedelta(days=6)  # Sunday
    week_dates = [start_date + timedelta(days=i) for i in range(7)]

    trk_stmt = select(Tracker).where(
        Tracker.user_id == user_id,
        Tracker.visibility == "standard",
        Tracker.show_in_calendar.is_(True),
    )
    if not include_archived:
        trk_stmt = trk_stmt.where(Tracker.is_archived.is_(False))
    trk_stmt = trk_stmt.order_by(
        Tracker.is_archived.asc(), Tracker.sort_order.asc(), Tracker.name.asc()
    )
    trackers = list(db.scalars(trk_stmt).all())
    tracker_ids = [t.id for t in trackers]

    ws_names: dict[uuid.UUID, str] = {
        ws.id: ws.name
        for ws in db.scalars(select(Workspace).where(Workspace.user_id == user_id)).all()
    }
    summaries_map: dict[tuple[uuid.UUID, date], TrackerDailySummary] = {
        (s.tracker_id, s.record_date): s
        for s in repository.list_summaries_for_trackers_in_range(
            db, user_id, tracker_ids, start_date, end_date
        )
    }
    tracker_marks_map: dict[tuple[uuid.UUID, date], CalendarDayMark] = {}
    if tracker_ids:
        for m in repository.list_marks_in_range(
            db,
            user_id,
            scope_type="tracker",
            from_date=start_date,
            to_date=end_date,
            exclude_private=True,
        ):
            if m.tracker_id is not None:
                tracker_marks_map[(m.tracker_id, m.record_date)] = m

    overall_marks_map: dict[date, CalendarDayMark] = {
        m.record_date: m
        for m in repository.list_marks_in_range(
            db,
            user_id,
            scope_type="overall",
            from_date=start_date,
            to_date=end_date,
            exclude_private=True,
        )
    }
    flags_map: dict[date, DailyRecord] = {
        r.record_date: r
        for r in repository.list_daily_records_in_range(db, user_id, start_date, end_date)
    }

    day_headers: list[CalendarWeekDayHeader] = []
    for d in week_dates:
        f = flags_map.get(d)
        om = overall_marks_map.get(d)
        day_headers.append(
            CalendarWeekDayHeader(
                record_date=d,
                day_of_week=d.weekday(),
                is_today=(d == today),
                is_rest_day=bool(f and f.is_rest_day),
                is_sick_or_travel_day=bool(f and f.is_sick_or_travel_day),
                overall_mark=_mark_to_read(om) if om is not None else None,
            )
        )

    rows: list[CalendarWeekTrackerRow] = []
    for t in trackers:
        cells: list[CalendarWeekCell] = []
        logged_days = 0
        complete_days = 0
        total_entries = 0
        for d in week_dates:
            sched = is_tracker_scheduled(t.schedule_json, d)
            st = resolve_tracker_day_state(
                summary=summaries_map.get((t.id, d)),
                mark=tracker_marks_map.get((t.id, d)),
                flag=flags_map.get(d),
                is_scheduled=sched,
            )
            if st["entry_count"] > 0:
                logged_days += 1
                total_entries += st["entry_count"]
            if st["status_kind"] == "complete":
                complete_days += 1
            cells.append(
                CalendarWeekCell(
                    record_date=d,
                    is_scheduled=sched,
                    is_exempt=st["is_exempt"],
                    entry_count=st["entry_count"],
                    aggregated_value=st["aggregated_value"],
                    status_key=st["status_key"],
                    status_label=st["status_label"],
                    status_kind=st["status_kind"],
                    status_source=st["status_source"],
                    status_color_token=st["status_color_token"],
                    has_manual_mark=st["has_manual_mark"],
                    has_notes=st["has_notes"],
                    computed_rating=st["computed_rating"],
                    rating_scale_max=st["rating_scale_max"],
                )
            )
        rows.append(
            CalendarWeekTrackerRow(
                tracker_id=t.id,
                tracker_name=t.name,
                tracker_icon=t.icon,
                tracker_color_token=t.color_token,
                tracking_mode=t.tracking_mode,
                entry_mode=t.entry_mode,
                workspace_id=t.workspace_id,
                workspace_name=ws_names.get(t.workspace_id) if t.workspace_id is not None else None,
                is_archived=t.is_archived,
                cells=cells,
                week_logged_days=logged_days,
                week_complete_days=complete_days,
                week_total_entries=total_entries,
            )
        )

    return CalendarWeekRead(
        start_date=start_date,
        end_date=end_date,
        today=today,
        timezone=tz,
        days=day_headers,
        rows=rows,
    )
