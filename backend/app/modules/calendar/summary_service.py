"""Deterministic daily summary computation & rebuild service (ARD-09, ARD-10, ARD-14, ARD-15)."""

import calendar as py_calendar
import uuid
from collections import defaultdict
from collections.abc import Sequence
from datetime import date
from decimal import Decimal
from typing import Any

from fastapi import status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.timezones import utc_now
from app.models.daily_record import DailyRecord
from app.modules.calendar import repository
from app.modules.calendar.models import CalendarDayMark, TrackerDailySummary
from app.modules.calendar.schemas import (
    CalendarMonthDay,
    CalendarMonthRead,
    DailySummaryRead,
    DayFlagsRead,
    DayFlagsUpdate,
    DayInspectorSummariesRead,
    DayMarkRead,
    RebuildRequest,
    RebuildResponse,
)
from app.modules.settings import repository as settings_repository
from app.modules.trackers.aggregation_engine import EntryRecord, compute_day_field_aggregates
from app.modules.trackers.models import Tracker, TrackerEntry, TrackerField
from app.modules.trackers.rating_engine import evaluate_rating
from app.modules.trackers.status_resolver import is_tracker_scheduled, resolve_day_status
from app.modules.trackers.validator import FieldSpec, extract_primary_values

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


def _summary_to_read(row: TrackerDailySummary, tracker: Tracker | None = None) -> DailySummaryRead:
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
    return DayInspectorSummariesRead(
        record_date=record_date,
        flags=flags,
        overall_mark=_mark_to_read(overall_mark_row) if overall_mark_row is not None else None,
        summaries=[_summary_to_read(s, t) for s, t in pairs],
    )


def get_overall_month(
    db: Session,
    user_id: uuid.UUID,
    year: int,
    month: int,
) -> CalendarMonthRead:
    """Monthly overall calendar excluding private trackers (ARD-10, ARD-11)."""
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
        logged_cnt = sum(1 for s in day_sums if s.entry_count > 0)
        sched_cnt = sum(1 for t in std_trackers if is_tracker_scheduled(t.schedule_json, d))
        mark = marks_by_date.get(d)
        flag = flags_by_date.get(d)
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
            # Aggregate status across standard summaries logged that day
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

        days.append(
            CalendarMonthDay(
                record_date=d,
                status_key=status_key,
                status_label=status_label,
                status_kind=status_kind,  # type: ignore[arg-type]
                status_source=status_source,
                status_color_token=status_color,
                logged_tracker_count=logged_cnt,
                scheduled_tracker_count=sched_cnt,
                has_manual_mark=mark is not None,
                has_notes=bool(mark and mark.notes),
                is_rest_day=is_rest,
                is_sick_or_travel_day=is_travel,
                zero_spend_confirmed=bool(flag and flag.zero_spend_confirmed),
                manual_mark=_mark_to_read(mark) if mark is not None else None,
            )
        )

    return CalendarMonthRead(
        year=year,
        month=month,
        scope="overall",
        tracker_id=None,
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
        s = summaries_by_date.get(d)
        mark = marks_by_date.get(d)
        flag = flags_by_date.get(d)
        is_rest = bool(flag and flag.is_rest_day)
        is_travel = bool(flag and flag.is_sick_or_travel_day)
        sched = is_tracker_scheduled(tracker.schedule_json, d)

        if s is not None:
            status_key = s.status_key
            status_label = s.status_label_snapshot
            status_kind = s.status_kind
            status_source = s.status_source
            status_color = s.status_color_token
            entry_cnt = s.entry_count
            rating_s = f"{s.computed_rating:.2f}" if s.computed_rating is not None else None
            rating_max_s = f"{s.rating_scale_max:.2f}" if s.rating_scale_max is not None else None
        elif mark is not None:
            status_key = mark.status_key
            status_label = mark.status_label_snapshot
            status_kind = mark.status_kind
            status_source = "manual_mark"
            status_color = mark.color_token_snapshot
            entry_cnt = 0
            rating_s = None
            rating_max_s = None
        elif is_rest or is_travel:
            status_key = "neutral"
            status_label = "Rest / Neutral"
            status_kind = "neutral"
            status_source = "exemption"
            status_color = "#475569"
            entry_cnt = 0
            rating_s = None
            rating_max_s = None
        else:
            status_key = "unlogged"
            status_label = "Unlogged"
            status_kind = "unlogged"
            status_source = "unlogged"
            status_color = "#1F2631"
            entry_cnt = 0
            rating_s = None
            rating_max_s = None

        days.append(
            CalendarMonthDay(
                record_date=d,
                status_key=status_key,
                status_label=status_label,
                status_kind=status_kind,  # type: ignore[arg-type]
                status_source=status_source,
                status_color_token=status_color,
                logged_tracker_count=1 if entry_cnt > 0 else 0,
                scheduled_tracker_count=1 if sched else 0,
                has_manual_mark=mark is not None,
                has_notes=bool(mark and mark.notes),
                is_rest_day=is_rest,
                is_sick_or_travel_day=is_travel,
                zero_spend_confirmed=bool(flag and flag.zero_spend_confirmed),
                manual_mark=_mark_to_read(mark) if mark is not None else None,
                computed_rating=rating_s,
                rating_scale_max=rating_max_s,
            )
        )

    return CalendarMonthRead(
        year=year,
        month=month,
        scope="tracker",
        tracker_id=tracker_id,
        days=days,
    )
