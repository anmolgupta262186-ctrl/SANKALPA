"""Domain service for customizable dashboard widgets and batched today read (ARD-06, ARD-11)."""

import uuid
from collections import defaultdict
from datetime import date, timedelta
from typing import Any

from fastapi import status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.timezones import utc_now
from app.models.daily_record import DailyRecord
from app.modules.calendar import repository as calendar_repository
from app.modules.calendar.models import CalendarDayMark, TrackerDailySummary
from app.modules.calendar.schemas import CalendarHeatmapDay, DayFlagsRead, DayMarkRead
from app.modules.calendar.summary_service import (
    get_user_calendar_context,
    resolve_overall_day_state,
    resolve_tracker_day_state,
)
from app.modules.dashboard import repository
from app.modules.dashboard.models import DashboardWidget
from app.modules.dashboard.schemas import (
    DashboardRecentNote,
    DashboardStreakSummary,
    DashboardTodayRead,
    DashboardTodaySummary,
    DashboardTrackerSnapshot,
    DashboardTrendPoint,
    DashboardWorkspaceSnapshot,
    WidgetCreate,
    WidgetRead,
    WidgetUpdate,
)
from app.modules.gamification import service as gamification_service
from app.modules.reflections import service as reflections_service
from app.modules.scoring import repository as scoring_repository
from app.modules.scoring import service as scoring_service
from app.modules.trackers.models import Tracker, TrackerField
from app.modules.trackers.status_resolver import is_tracker_scheduled
from app.modules.workspaces.models import Workspace
from app.modules.workspaces.schemas import ReorderRequest

MAX_WIDGETS_PER_USER = 24
ALLOWED_WINDOWS: frozenset[str] = frozenset({"today", "7d", "30d"})
ALLOWED_HEATMAP_DAYS: frozenset[int] = frozenset({91, 180, 365})

_DEFAULT_WIDGETS: tuple[tuple[str, str, int], ...] = (
    ("score_ring", "md", 0),
    ("calendar_heatmap", "lg", 1),
    ("streak_xp", "sm", 2),
)


def _to_read(row: DashboardWidget) -> WidgetRead:
    return WidgetRead(
        id=row.id,
        user_id=row.user_id,
        widget_type=row.widget_type,  # type: ignore[arg-type]
        title_override=row.title_override,
        config_json=dict(row.config_json or {}),
        is_pinned=row.is_pinned,
        size=row.size,  # type: ignore[arg-type]
        sort_order=row.sort_order,
        created_at_utc=row.created_at_utc,
        updated_at_utc=row.updated_at_utc,
        version=row.version,
    )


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


def _validate_widget_config_targets(
    db: Session,
    user_id: uuid.UUID,
    config_json: dict[str, Any],
) -> None:
    raw_tid = config_json.get("tracker_id")
    if raw_tid is not None:
        try:
            tid = uuid.UUID(str(raw_tid))
        except ValueError as exc:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message="config_json.tracker_id must be a valid UUID.",
            ) from exc
        tracker = db.scalar(select(Tracker).where(Tracker.user_id == user_id, Tracker.id == tid))
        if tracker is None:
            raise AppError(
                status_code=status.HTTP_404_NOT_FOUND,
                code="TRACKER_NOT_FOUND",
                message="Referenced tracker not found.",
            )
        if tracker.visibility == "private":
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="PRIVATE_TRACKER_DISALLOWED_ON_DASHBOARD",
                message="Private trackers cannot be pinned or displayed on the Dashboard.",
            )

    raw_wid = config_json.get("workspace_id")
    if raw_wid is not None:
        try:
            wid = uuid.UUID(str(raw_wid))
        except ValueError as exc:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message="config_json.workspace_id must be a valid UUID.",
            ) from exc
        ws = db.scalar(select(Workspace).where(Workspace.user_id == user_id, Workspace.id == wid))
        if ws is None:
            raise AppError(
                status_code=status.HTTP_404_NOT_FOUND,
                code="WORKSPACE_NOT_FOUND",
                message="Referenced workspace not found.",
            )

    raw_window = config_json.get("window")
    if raw_window is not None and str(raw_window) not in ALLOWED_WINDOWS:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message="config_json.window must be one of 'today', '7d', or '30d'.",
        )

    raw_days = config_json.get("window_days")
    if raw_days is not None and (
        isinstance(raw_days, bool)
        or not isinstance(raw_days, int)
        or raw_days not in ALLOWED_HEATMAP_DAYS
    ):
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message="config_json.window_days must be 91, 180, or 365.",
        )


def _private_tracker_id_set(db: Session, user_id: uuid.UUID) -> set[str]:
    return {
        str(tid)
        for tid in db.scalars(
            select(Tracker.id).where(
                Tracker.user_id == user_id,
                Tracker.visibility == "private",
            )
        ).all()
    }


def _seed_defaults(db: Session, user_id: uuid.UUID) -> None:
    now = utc_now()
    for w_type, size, order in _DEFAULT_WIDGETS:
        db.add(
            DashboardWidget(
                id=uuid.uuid4(),
                user_id=user_id,
                widget_type=w_type,
                title_override=None,
                config_json={},
                is_pinned=False,
                size=size,
                sort_order=order,
                created_at_utc=now,
                updated_at_utc=now,
                version=1,
            )
        )


def _ensure_starter_widgets(db: Session, user_id: uuid.UUID) -> None:
    if repository.count_widgets(db, user_id) > 0:
        return
    _seed_defaults(db, user_id)
    db.commit()


def remove_widgets_for_tracker(
    db: Session,
    user_id: uuid.UUID,
    tracker_id: uuid.UUID,
) -> int:
    """Delete dashboard widgets referencing tracker_id without committing (caller owns tx)."""
    tid_str = str(tracker_id)
    removed = 0
    for widget in repository.list_widgets(db, user_id):
        if str((widget.config_json or {}).get("tracker_id", "")) == tid_str:
            db.delete(widget)
            removed += 1
    return removed


def list_widgets(db: Session, user_id: uuid.UUID) -> list[WidgetRead]:
    _ensure_starter_widgets(db, user_id)
    private_tracker_ids = _private_tracker_id_set(db, user_id)
    rows = repository.list_widgets(db, user_id)
    return [
        _to_read(r)
        for r in rows
        if str((r.config_json or {}).get("tracker_id", "")) not in private_tracker_ids
    ]


def create_widget(db: Session, user_id: uuid.UUID, payload: WidgetCreate) -> WidgetRead:
    if repository.count_widgets(db, user_id) >= MAX_WIDGETS_PER_USER:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="WIDGET_LIMIT_REACHED",
            message=f"You can have at most {MAX_WIDGETS_PER_USER} dashboard widgets.",
        )
    _validate_widget_config_targets(db, user_id, payload.config_json)
    now = utc_now()
    row = DashboardWidget(
        id=uuid.uuid4(),
        user_id=user_id,
        widget_type=payload.widget_type,
        title_override=payload.title_override,
        config_json=payload.config_json,
        is_pinned=payload.is_pinned,
        size=payload.size,
        sort_order=payload.sort_order,
        created_at_utc=now,
        updated_at_utc=now,
        version=1,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _to_read(row)


def update_widget(
    db: Session,
    user_id: uuid.UUID,
    widget_id: uuid.UUID,
    payload: WidgetUpdate,
) -> WidgetRead:
    row = repository.get_widget_by_id(db, user_id, widget_id)
    if row is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="WIDGET_NOT_FOUND",
            message="Dashboard widget not found.",
        )
    if row.version != payload.version:
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code="VERSION_CONFLICT",
            message="Widget was updated elsewhere. Reload and try again.",
            details={"expected_version": payload.version, "actual_version": row.version},
        )
    if payload.config_json is not None:
        _validate_widget_config_targets(db, user_id, payload.config_json)
        row.config_json = payload.config_json
    if "title_override" in payload.model_fields_set:
        row.title_override = payload.title_override
    if payload.is_pinned is not None:
        row.is_pinned = payload.is_pinned
    if payload.size is not None:
        row.size = payload.size
    if payload.sort_order is not None:
        row.sort_order = payload.sort_order
    row.version += 1
    row.updated_at_utc = utc_now()
    db.commit()
    db.refresh(row)
    return _to_read(row)


def delete_widget(db: Session, user_id: uuid.UUID, widget_id: uuid.UUID) -> None:
    row = repository.get_widget_by_id(db, user_id, widget_id)
    if row is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="WIDGET_NOT_FOUND",
            message="Dashboard widget not found.",
        )
    db.delete(row)
    db.commit()


def reorder_widgets(
    db: Session,
    user_id: uuid.UUID,
    payload: ReorderRequest,
) -> list[WidgetRead]:
    rows = {w.id: w for w in repository.list_widgets(db, user_id)}
    for wid in payload.ordered_ids:
        if wid not in rows:
            raise AppError(
                status_code=status.HTTP_404_NOT_FOUND,
                code="WIDGET_NOT_FOUND",
                message="Dashboard widget not found.",
            )
    now = utc_now()
    for idx, wid in enumerate(payload.ordered_ids):
        w = rows[wid]
        if w.sort_order != idx:
            w.sort_order = idx
            w.version += 1
            w.updated_at_utc = now
    db.commit()
    private_tracker_ids = _private_tracker_id_set(db, user_id)
    return [
        _to_read(r)
        for r in repository.list_widgets(db, user_id)
        if str((r.config_json or {}).get("tracker_id", "")) not in private_tracker_ids
    ]


def reset_widgets(db: Session, user_id: uuid.UUID) -> list[WidgetRead]:
    """Restore sensible default dashboard widget layout atomically."""
    db.execute(delete(DashboardWidget).where(DashboardWidget.user_id == user_id))
    db.flush()
    _seed_defaults(db, user_id)
    db.commit()
    return [_to_read(r) for r in repository.list_widgets(db, user_id)]


def _compute_streak_from_dates(
    today: date,
    active_dates: set[date],
    exempt_dates: set[date],
) -> int:
    """Count consecutive active days ending today or yesterday, bridging rest/exempt days."""
    streak = 0
    cursor = today
    # Allow today to be unlogged without breaking yesterday's active streak
    if cursor not in active_dates:
        cursor = today - timedelta(days=1)
    for _ in range(91):
        if cursor in active_dates:
            streak += 1
            cursor -= timedelta(days=1)
        elif cursor in exempt_dates:
            cursor -= timedelta(days=1)
        else:
            break
    return streak


def get_dashboard_today(db: Session, user_id: uuid.UUID) -> DashboardTodayRead:
    """Single batched dashboard read strictly excluding private trackers (ARD-06, ARD-11)."""
    tz, week_start_day, today = get_user_calendar_context(db, user_id)
    widgets = list_widgets(db, user_id)

    window_start = today - timedelta(days=90)
    date_7d = today - timedelta(days=6)
    date_30d = today - timedelta(days=29)

    # Batch 1: active standard trackers
    std_trackers = list(
        db.scalars(
            select(Tracker)
            .where(
                Tracker.user_id == user_id,
                Tracker.visibility == "standard",
                Tracker.is_archived.is_(False),
            )
            .order_by(Tracker.sort_order.asc(), Tracker.name.asc())
        ).all()
    )
    std_tracker_ids = [t.id for t in std_trackers]
    std_tracker_map = {str(t.id): t for t in std_trackers}
    calendar_trackers = [t for t in std_trackers if t.show_in_calendar]

    # Batch 2: active workspaces
    workspaces = list(
        db.scalars(
            select(Workspace)
            .where(Workspace.user_id == user_id, Workspace.is_archived.is_(False))
            .order_by(Workspace.sort_order.asc(), Workspace.name.asc())
        ).all()
    )

    # Batch 3: primary metric units
    primary_units: dict[uuid.UUID, str | None] = {}
    if std_tracker_ids:
        for f in db.scalars(
            select(TrackerField).where(
                TrackerField.user_id == user_id,
                TrackerField.tracker_id.in_(std_tracker_ids),
                TrackerField.is_primary_metric.is_(True),
                TrackerField.is_archived.is_(False),
            )
        ).all():
            primary_units[f.tracker_id] = f.unit

    # Batch 4: 91-day summaries for standard trackers
    all_summaries = calendar_repository.list_summaries_for_trackers_in_range(
        db, user_id, std_tracker_ids, window_start, today
    )
    summaries_by_tracker_date: dict[tuple[uuid.UUID, date], TrackerDailySummary] = {}
    calendar_sums_by_date: dict[date, list[TrackerDailySummary]] = defaultdict(list)
    cal_tracker_id_set = {t.id for t in calendar_trackers}
    for s in all_summaries:
        summaries_by_tracker_date[(s.tracker_id, s.record_date)] = s
        if s.tracker_id in cal_tracker_id_set:
            calendar_sums_by_date[s.record_date].append(s)

    # Batch 5: overall manual marks (91d)
    overall_marks_by_date: dict[date, CalendarDayMark] = {
        m.record_date: m
        for m in calendar_repository.list_marks_in_range(
            db,
            user_id,
            scope_type="overall",
            from_date=window_start,
            to_date=today,
            exclude_private=True,
        )
    }

    # Batch 6: daily flags (91d)
    flags_by_date: dict[date, DailyRecord] = {
        r.record_date: r
        for r in calendar_repository.list_daily_records_in_range(db, user_id, window_start, today)
    }
    exempt_dates: set[date] = {
        d for d, r in flags_by_date.items() if r.is_rest_day or r.is_sick_or_travel_day
    }

    # Recent 91-day overall heatmap + streak
    sched_by_weekday = [
        sum(
            1
            for t in calendar_trackers
            if is_tracker_scheduled(t.schedule_json, date(2024, 1, 1 + wd))
        )
        for wd in range(7)
    ]
    recent_heatmap: list[CalendarHeatmapDay] = []
    overall_active_dates: set[date] = set()
    active_days_30d = 0
    total_entries_30d = 0

    cur = window_start
    while cur <= today:
        st = resolve_overall_day_state(
            day_sums=calendar_sums_by_date.get(cur, ()),
            mark=overall_marks_by_date.get(cur),
            flag=flags_by_date.get(cur),
            scheduled_count=sched_by_weekday[cur.weekday()],
        )
        if st["entry_count"] > 0 or st["has_manual_mark"]:
            overall_active_dates.add(cur)
        if cur >= date_30d:
            if st["entry_count"] > 0 or st["has_manual_mark"]:
                active_days_30d += 1
            total_entries_30d += st["entry_count"]
        recent_heatmap.append(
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

    # Per-tracker snapshots + today tallies
    today_flag = flags_by_date.get(today)
    today_mark = overall_marks_by_date.get(today)
    tracker_snapshots: dict[str, DashboardTrackerSnapshot] = {}
    scheduled_today = 0
    logged_today = 0
    complete_today = 0
    partial_today = 0
    missed_today = 0
    unlogged_today = 0
    total_entries_today = 0

    for t in std_trackers:
        is_sched_today = is_tracker_scheduled(t.schedule_json, today)
        t_sum_today = summaries_by_tracker_date.get((t.id, today))
        t_state = resolve_tracker_day_state(
            summary=t_sum_today,
            mark=None,
            flag=today_flag,
            is_scheduled=is_sched_today,
        )
        if is_sched_today:
            scheduled_today += 1
        if t_state["entry_count"] > 0:
            logged_today += 1
            total_entries_today += t_state["entry_count"]
        if t_state["status_kind"] == "complete":
            complete_today += 1
        elif t_state["status_kind"] == "partial":
            partial_today += 1
        elif t_state["status_kind"] == "missed":
            missed_today += 1
        elif t_state["status_kind"] == "unlogged":
            unlogged_today += 1

        logged_7d = 0
        complete_7d = 0
        logged_30d = 0
        complete_30d = 0
        t_active_dates: set[date] = set()
        d_cur = window_start
        while d_cur <= today:
            sum_row = summaries_by_tracker_date.get((t.id, d_cur))
            if sum_row is not None and sum_row.entry_count > 0:
                t_active_dates.add(d_cur)
                if d_cur >= date_30d:
                    logged_30d += 1
                    if sum_row.status_kind == "complete":
                        complete_30d += 1
                if d_cur >= date_7d:
                    logged_7d += 1
                    if sum_row.status_kind == "complete":
                        complete_7d += 1
            d_cur += timedelta(days=1)

        tracker_snapshots[str(t.id)] = DashboardTrackerSnapshot(
            tracker_id=t.id,
            tracker_name=t.name,
            tracker_icon=t.icon,
            tracker_color_token=t.color_token,
            tracking_mode=t.tracking_mode,
            entry_mode=t.entry_mode,
            primary_unit=primary_units.get(t.id),
            today_status_kind=t_state["status_kind"],
            today_status_label=t_state["status_label"],
            today_status_source=t_state["status_source"],
            today_status_color_token=t_state["status_color_token"],
            today_entry_count=t_state["entry_count"],
            today_aggregated_value=t_state["aggregated_value"],
            today_rating=t_state["computed_rating"],
            today_rating_scale_max=t_state["rating_scale_max"],
            logged_days_7d=logged_7d,
            complete_days_7d=complete_7d,
            logged_days_30d=logged_30d,
            complete_days_30d=complete_30d,
            current_streak_days=_compute_streak_from_dates(today, t_active_dates, exempt_dates),
        )

    # Workspace snapshots
    ws_trackers: dict[uuid.UUID, list[Tracker]] = defaultdict(list)
    for t in std_trackers:
        if t.workspace_id is not None:
            ws_trackers[t.workspace_id].append(t)

    workspace_snapshots: dict[str, DashboardWorkspaceSnapshot] = {}
    for ws in workspaces:
        ts = ws_trackers.get(ws.id, [])
        ws_sched = 0
        ws_logged = 0
        ws_entries_7d = 0
        for t in ts:
            if is_tracker_scheduled(t.schedule_json, today):
                ws_sched += 1
            s_today = summaries_by_tracker_date.get((t.id, today))
            if s_today is not None and s_today.entry_count > 0:
                ws_logged += 1
            d_cur = date_7d
            while d_cur <= today:
                ws_sum = summaries_by_tracker_date.get((t.id, d_cur))
                if ws_sum is not None:
                    ws_entries_7d += ws_sum.entry_count
                d_cur += timedelta(days=1)
        workspace_snapshots[str(ws.id)] = DashboardWorkspaceSnapshot(
            workspace_id=ws.id,
            slug=ws.slug,
            name=ws.name,
            color_token=ws.color_token,
            icon=ws.icon,
            tracker_count=len(ts),
            scheduled_today=ws_sched,
            logged_today=ws_logged,
            entries_last_7d=ws_entries_7d,
        )

    # Tracker-specific 91d heatmaps only for widgets referencing a standard tracker
    tracker_heatmaps: dict[str, list[CalendarHeatmapDay]] = {}
    for w in widgets:
        if w.widget_type != "calendar_heatmap":
            continue
        raw_tid = w.config_json.get("tracker_id")
        if raw_tid is None:
            continue
        tid_str = str(raw_tid)
        if tid_str in tracker_heatmaps or tid_str not in std_tracker_map:
            continue
        t = std_tracker_map[tid_str]
        t_days: list[CalendarHeatmapDay] = []
        d_cur = window_start
        while d_cur <= today:
            st = resolve_tracker_day_state(
                summary=summaries_by_tracker_date.get((t.id, d_cur)),
                mark=None,
                flag=flags_by_date.get(d_cur),
                is_scheduled=is_tracker_scheduled(t.schedule_json, d_cur),
            )
            t_days.append(
                CalendarHeatmapDay(
                    record_date=d_cur,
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
            d_cur += timedelta(days=1)
        tracker_heatmaps[tid_str] = t_days

    # Recent overall notes only (never private tracker notes)
    note_rows = list(
        db.scalars(
            select(CalendarDayMark)
            .where(
                CalendarDayMark.user_id == user_id,
                CalendarDayMark.scope_type == "overall",
                CalendarDayMark.notes.is_not(None),
            )
            .order_by(CalendarDayMark.record_date.desc())
            .limit(12)
        ).all()
    )
    recent_notes = [
        DashboardRecentNote(
            record_date=m.record_date,
            status_label=m.status_label_snapshot,
            status_kind=m.status_kind,
            color_token=m.color_token_snapshot,
            notes=m.notes,
        )
        for m in note_rows
        if m.notes and m.notes.strip()
    ][:7]

    today_flags_read = (
        DayFlagsRead(
            record_date=today_flag.record_date,
            day_timezone=today_flag.day_timezone,
            is_rest_day=today_flag.is_rest_day,
            is_sick_or_travel_day=today_flag.is_sick_or_travel_day,
            zero_spend_confirmed=today_flag.zero_spend_confirmed,
            version=today_flag.version,
        )
        if today_flag is not None
        else None
    )

    # Batch 7: 30-day persisted daily scores for analytics_trend widget (zero N+1)
    scores_30d = {
        sc.record_date: sc
        for sc in scoring_repository.list_current_scores_in_range(db, user_id, date_30d, today)
    }
    heatmap_by_date = {d.record_date: d for d in recent_heatmap}
    analytics_trend_30d: list[DashboardTrendPoint] = []
    t_cur = date_30d
    while t_cur <= today:
        sc_row = scores_30d.get(t_cur)
        hm_row = heatmap_by_date.get(t_cur)
        analytics_trend_30d.append(
            DashboardTrendPoint(
                record_date=t_cur,
                total_score=(
                    f"{sc_row.total_score:.2f}"
                    if sc_row is not None and sc_row.is_valid_day and sc_row.total_score is not None
                    else None
                ),
                coverage_pct=f"{sc_row.coverage_pct:.2f}" if sc_row is not None else None,
                is_valid_day=bool(sc_row and sc_row.is_valid_day),
                logged_count=hm_row.logged_tracker_count if hm_row is not None else 0,
                scheduled_count=hm_row.scheduled_tracker_count if hm_row is not None else 0,
                is_exempt=t_cur in exempt_dates,
            )
        )
        t_cur += timedelta(days=1)

    gamification_summary = gamification_service.get_dashboard_summary(db, user_id)

    return DashboardTodayRead(
        today=today,
        timezone=tz,
        week_start_day=week_start_day,
        widgets=widgets,
        today_summary=DashboardTodaySummary(
            total_standard_trackers=len(std_trackers),
            scheduled_today=scheduled_today,
            logged_today=logged_today,
            complete_today=complete_today,
            partial_today=partial_today,
            missed_today=missed_today,
            unlogged_today=unlogged_today,
            total_entries_today=total_entries_today,
            overall_mark=_mark_to_read(today_mark) if today_mark is not None else None,
            flags=today_flags_read,
        ),
        tracker_snapshots=tracker_snapshots,
        workspace_snapshots=workspace_snapshots,
        overall_streak=DashboardStreakSummary(
            current_active_streak_days=_compute_streak_from_dates(
                today, overall_active_dates, exempt_dates
            ),
            active_days_last_30d=active_days_30d,
            total_entries_last_30d=total_entries_30d,
        ),
        recent_heatmap=recent_heatmap,
        tracker_heatmaps=tracker_heatmaps,
        recent_notes=recent_notes,
        today_score=scoring_service.get_daily_score(db, user_id, today),
        today_reflection=reflections_service.get_daily_summary_for_dashboard(db, user_id, today),
        gamification=gamification_summary,
        analytics_trend_30d=analytics_trend_30d,
    )
