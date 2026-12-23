"""Read-only domain service for Analytics, Trends, Comparisons & Pearson r (M5)."""

import uuid
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from typing import Literal

from fastapi import status
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.modules.analytics import repository
from app.modules.analytics.engine import (
    CAUSATION_DISCLAIMER,
    MAX_AGGREGATED_RANGE_DAYS,
    MAX_DAILY_RANGE_DAYS,
    MIN_CORRELATION_SAMPLES,
    CorrelationResult,
    Granularity,
    bucket_key_and_range,
    compare_values,
    compute_basic_streaks,
    compute_pearson_correlation,
    compute_weekday_consistency,
    decimal_mean,
    decimal_stddev,
    fmt_dec,
    iter_dates,
    pct,
    q2,
    rollup_numeric_values,
)
from app.modules.analytics.schemas import (
    AnalyticsBreakdownRead,
    AnalyticsCompareRead,
    AnalyticsCorrelationsRead,
    AnalyticsOverviewRead,
    AnalyticsReflectionSummary,
    AnalyticsScorePoint,
    AnalyticsTrendsRead,
    ComparisonDeltaItem,
    CorrelationEvaluationRead,
    CorrelationPoint,
    CorrelationSeriesOption,
    DayStateDistribution,
    GroupBreakdownItem,
    PeriodWindowSummary,
    TrackerDeltaItem,
    TrackerPerformanceItem,
    TrendBucketPoint,
    WeekdayConsistencyItem,
)
from app.modules.calendar.models import TrackerDailySummary
from app.modules.calendar.summary_service import get_user_calendar_context
from app.modules.scoring.models import DailyScore
from app.modules.trackers.models import Tracker, TrackerField
from app.modules.trackers.status_resolver import is_tracker_scheduled

NUMERIC_FIELD_TYPES: frozenset[str] = frozenset({"number", "duration", "currency", "rating"})


def _resolve_date_range(
    today: date,
    from_date: date | None,
    to_date: date | None,
    preset: str | None,
    *,
    max_days: int,
) -> tuple[date, date]:
    end = to_date or today
    if from_date is not None:
        start = from_date
    elif preset == "7d":
        start = end - timedelta(days=6)
    elif preset == "90d":
        start = end - timedelta(days=89)
    elif preset == "1y":
        start = end - timedelta(days=364)
    else:
        start = end - timedelta(days=29)

    if end < start:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message="to_date must be on or after from_date.",
        )
    span = (end - start).days + 1
    if span > max_days:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message=f"Date range cannot exceed {max_days} days for this granularity.",
        )
    return start, end


def _assert_standard_tracker_if_provided(
    db: Session,
    user_id: uuid.UUID,
    tracker_id: uuid.UUID,
) -> Tracker:
    tracker = repository.get_tracker_by_id(db, user_id, tracker_id)
    if tracker is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="TRACKER_NOT_FOUND",
            message="Tracker not found.",
        )
    if tracker.visibility == "private":
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="PRIVATE_TRACKER_DISALLOWED_IN_ANALYTICS",
            message="Private trackers are excluded from shared analytics.",
        )
    return tracker


def _reflection_summary(
    db: Session,
    user_id: uuid.UUID,
    from_date: date,
    to_date: date,
) -> AnalyticsReflectionSummary:
    daily_rows = repository.list_reflections_in_range(
        db,
        user_id,
        period_type="daily",
        from_key=from_date.isoformat(),
        to_key=to_date.isoformat(),
    )
    iso_from = from_date.isocalendar()
    iso_to = to_date.isocalendar()
    weekly_rows = repository.list_reflections_in_range(
        db,
        user_id,
        period_type="weekly",
        from_key=f"{iso_from.year:04d}-W{iso_from.week:02d}",
        to_key=f"{iso_to.year:04d}-W{iso_to.week:02d}",
    )
    monthly_rows = repository.list_reflections_in_range(
        db,
        user_id,
        period_type="monthly",
        from_key=f"{from_date.year:04d}-{from_date.month:02d}",
        to_key=f"{to_date.year:04d}-{to_date.month:02d}",
    )
    moods = [Decimal(r.mood_rating) for r in daily_rows if r.mood_rating is not None]
    energies = [Decimal(r.energy_rating) for r in daily_rows if r.energy_rating is not None]
    honesty = sum(1 for r in daily_rows if r.honesty_check_completed)
    return AnalyticsReflectionSummary(
        daily_count=len(daily_rows),
        weekly_count=len(weekly_rows),
        monthly_count=len(monthly_rows),
        honesty_checks_completed=honesty,
        avg_mood=fmt_dec(decimal_mean(moods)),
        avg_energy=fmt_dec(decimal_mean(energies)),
    )


def _index_summaries(
    summaries: list[TrackerDailySummary],
) -> tuple[
    dict[date, list[TrackerDailySummary]],
    dict[tuple[uuid.UUID, date], TrackerDailySummary],
]:
    by_date: dict[date, list[TrackerDailySummary]] = defaultdict(list)
    by_td: dict[tuple[uuid.UUID, date], TrackerDailySummary] = {}
    for s in summaries:
        by_date[s.record_date].append(s)
        by_td[(s.tracker_id, s.record_date)] = s
    return by_date, by_td


def _day_counts_for_dates(
    dates_in_scope: list[date],
    trackers: list[Tracker],
    by_td: dict[tuple[uuid.UUID, date], TrackerDailySummary],
    exempt_dates: set[date],
    score_by_date: dict[date, DailyScore],
) -> tuple[
    DayStateDistribution,
    dict[date, int],
    dict[date, int],
    dict[date, int],
    set[date],
    int,
]:
    sched_by_date: dict[date, int] = {}
    logged_by_date: dict[date, int] = {}
    complete_by_date: dict[date, int] = {}
    active_dates: set[date] = set()

    logged_days = 0
    complete_days = 0
    partial_days = 0
    missed_days = 0
    exempt_days = 0
    unlogged_days = 0
    not_scheduled_days = 0
    valid_score_days = 0
    insuff_cov_days = 0
    total_entries = 0

    for d in dates_in_scope:
        is_ex = d in exempt_dates
        sched_cnt = 0
        logged_cnt = 0
        complete_cnt = 0
        partial_cnt = 0
        missed_cnt = 0
        for t in trackers:
            s = by_td.get((t.id, d))
            is_sched = s.is_scheduled if s is not None else is_tracker_scheduled(t.schedule_json, d)
            if is_sched:
                sched_cnt += 1
            if s is not None and s.entry_count > 0:
                logged_cnt += 1
                total_entries += s.entry_count
                if s.status_kind == "complete":
                    complete_cnt += 1
                elif s.status_kind == "partial":
                    partial_cnt += 1
                elif s.status_kind == "missed":
                    missed_cnt += 1

        sched_by_date[d] = sched_cnt
        logged_by_date[d] = logged_cnt
        complete_by_date[d] = complete_cnt

        sc = score_by_date.get(d)
        if sc is not None:
            if sc.is_valid_day and sc.total_score is not None:
                valid_score_days += 1
            elif sc.scheduled_scored_count > 0:
                insuff_cov_days += 1

        if is_ex:
            exempt_days += 1
            if logged_cnt > 0:
                active_dates.add(d)
            continue

        if logged_cnt > 0:
            logged_days += 1
            active_dates.add(d)
            if complete_cnt > 0 and partial_cnt == 0 and missed_cnt == 0:
                complete_days += 1
            elif missed_cnt > 0 and complete_cnt == 0 and partial_cnt == 0:
                missed_days += 1
            else:
                partial_days += 1
        elif sched_cnt == 0:
            not_scheduled_days += 1
        else:
            unlogged_days += 1

    dist = DayStateDistribution(
        total_days=len(dates_in_scope),
        logged_days=logged_days,
        complete_days=complete_days,
        partial_days=partial_days,
        missed_days=missed_days,
        exempt_days=exempt_days,
        unlogged_days=unlogged_days,
        not_scheduled_days=not_scheduled_days,
        valid_score_days=valid_score_days,
        insufficient_coverage_days=insuff_cov_days,
    )
    return dist, sched_by_date, logged_by_date, complete_by_date, active_dates, total_entries


def get_overview(
    db: Session,
    user_id: uuid.UUID,
    *,
    from_date: date | None = None,
    to_date: date | None = None,
    preset: str | None = "30d",
    include_archived: bool = False,
) -> AnalyticsOverviewRead:
    tz, week_start_day, today = get_user_calendar_context(db, user_id)
    start, end = _resolve_date_range(
        today, from_date, to_date, preset, max_days=MAX_DAILY_RANGE_DAYS
    )
    dates = list(iter_dates(start, end))

    trackers = repository.list_standard_trackers(db, user_id, include_archived=include_archived)
    t_ids = [t.id for t in trackers]
    summaries = repository.list_summaries_in_range(db, user_id, t_ids, start, end)
    _by_date, by_td = _index_summaries(summaries)

    flags = repository.list_daily_records_in_range(db, user_id, start, end)
    exempt_dates = {r.record_date for r in flags if r.is_rest_day or r.is_sick_or_travel_day}

    scores = repository.list_current_scores_in_range(db, user_id, start, end)
    score_by_date = {s.record_date: s for s in scores}

    dist, sched_by_date, logged_by_date, complete_by_date, active_dates, total_entries = (
        _day_counts_for_dates(dates, trackers, by_td, exempt_dates, score_by_date)
    )

    valid_scores = [s.total_score for s in scores if s.is_valid_day and s.total_score is not None]
    oq_vals = [s.output_quality_index for s in scores if s.output_quality_index is not None]
    best_score_row = max(
        (s for s in scores if s.is_valid_day and s.total_score is not None),
        key=lambda r: (r.total_score or Decimal("-1"), r.record_date),
        default=None,
    )
    latest_consistency = next(
        (s.consistency_index_14d for s in reversed(scores) if s.consistency_index_14d is not None),
        None,
    )

    sched_non_exempt_days = sum(
        1 for d in dates if d not in exempt_dates and sched_by_date.get(d, 0) > 0
    )
    logged_sched_days = sum(
        1
        for d in dates
        if d not in exempt_dates and sched_by_date.get(d, 0) > 0 and logged_by_date.get(d, 0) > 0
    )
    cur_streak, long_streak = compute_basic_streaks(dates, active_dates, exempt_dates)

    valid_score_map: dict[date, Decimal | None] = {
        d: (
            score_by_date[d].total_score
            if d in score_by_date and score_by_date[d].is_valid_day
            else None
        )
        for d in dates
    }
    weekday_rows = compute_weekday_consistency(
        dates, sched_by_date, logged_by_date, complete_by_date, exempt_dates, valid_score_map
    )

    score_points: list[AnalyticsScorePoint] = []
    for d in dates:
        sc = score_by_date.get(d)
        score_points.append(
            AnalyticsScorePoint(
                record_date=d,
                total_score=(
                    fmt_dec(sc.total_score) if sc is not None and sc.is_valid_day else None
                ),
                coverage_pct=fmt_dec(sc.coverage_pct) if sc is not None else None,
                is_valid_day=bool(sc and sc.is_valid_day),
                is_exempt=d in exempt_dates,
                logged_count=logged_by_date.get(d, 0),
                scheduled_count=sched_by_date.get(d, 0),
                formula_version=sc.formula_version if sc is not None else None,
            )
        )

    return AnalyticsOverviewRead(
        from_date=start,
        to_date=end,
        timezone=tz,
        week_start_day=week_start_day,
        include_archived=include_archived,
        standard_tracker_count=len(trackers),
        avg_score=fmt_dec(decimal_mean(valid_scores)),
        score_stddev=fmt_dec(decimal_stddev(valid_scores)),
        best_score=fmt_dec(best_score_row.total_score) if best_score_row else None,
        best_score_date=best_score_row.record_date if best_score_row else None,
        coverage_pct=fmt_dec(pct(logged_sched_days, sched_non_exempt_days)),
        completion_rate_pct=fmt_dec(pct(dist.complete_days, dist.logged_days)),
        consistency_index_14d=fmt_dec(latest_consistency),
        avg_output_quality_index=fmt_dec(decimal_mean(oq_vals)),
        current_streak_days=cur_streak,
        longest_streak_days=long_streak,
        total_entries=total_entries,
        day_states=dist,
        weekday_consistency=[WeekdayConsistencyItem(**r) for r in weekday_rows],  # type: ignore[arg-type]
        reflections=_reflection_summary(db, user_id, start, end),
        daily_scores=score_points,
    )


def get_trends(
    db: Session,
    user_id: uuid.UUID,
    *,
    from_date: date | None = None,
    to_date: date | None = None,
    granularity: Granularity = "daily",
    tracker_id: uuid.UUID | None = None,
    workspace_id: uuid.UUID | None = None,
    category_id: uuid.UUID | None = None,
    include_archived: bool = False,
) -> AnalyticsTrendsRead:
    tz, week_start_day, today = get_user_calendar_context(db, user_id)
    max_days = MAX_DAILY_RANGE_DAYS if granularity == "daily" else MAX_AGGREGATED_RANGE_DAYS
    default_preset = (
        "90d" if granularity == "weekly" else ("1y" if granularity != "daily" else "30d")
    )
    start, end = _resolve_date_range(today, from_date, to_date, default_preset, max_days=max_days)

    scope: Literal["overall", "tracker", "workspace", "category"] = "overall"
    scope_id: uuid.UUID | None = None
    scope_name: str | None = None

    all_std = repository.list_standard_trackers(db, user_id, include_archived=include_archived)
    trackers = all_std
    metric_unit: str | None = None
    metric_agg_mode: str | None = None

    if tracker_id is not None:
        t = _assert_standard_tracker_if_provided(db, user_id, tracker_id)
        scope = "tracker"
        scope_id = t.id
        scope_name = t.name
        trackers = [t]
        pf = repository.list_primary_fields(db, user_id, [t.id]).get(t.id)
        if pf is not None:
            metric_unit = pf.unit
            metric_agg_mode = pf.aggregation_mode
    elif category_id is not None:
        cats = {c.id: c for c in repository.list_categories(db, user_id, include_archived=True)}
        cat = cats.get(category_id)
        if cat is None:
            raise AppError(
                status_code=status.HTTP_404_NOT_FOUND,
                code="CATEGORY_NOT_FOUND",
                message="Category not found.",
            )
        scope = "category"
        scope_id = cat.id
        scope_name = cat.name
        trackers = [t for t in all_std if t.category_id == category_id]
    elif workspace_id is not None:
        wss = {w.id: w for w in repository.list_workspaces(db, user_id, include_archived=True)}
        ws = wss.get(workspace_id)
        if ws is None:
            raise AppError(
                status_code=status.HTTP_404_NOT_FOUND,
                code="WORKSPACE_NOT_FOUND",
                message="Workspace not found.",
            )
        scope = "workspace"
        scope_id = ws.id
        scope_name = ws.name
        trackers = [t for t in all_std if t.workspace_id == workspace_id]

    t_ids = [t.id for t in trackers]
    summaries = repository.list_summaries_in_range(db, user_id, t_ids, start, end)
    _by_date, by_td = _index_summaries(summaries)
    flags = repository.list_daily_records_in_range(db, user_id, start, end)
    exempt_dates = {r.record_date for r in flags if r.is_rest_day or r.is_sick_or_travel_day}

    scores = repository.list_current_scores_in_range(db, user_id, start, end)
    score_by_date = {s.record_date: s for s in scores}

    # For tracker/workspace/category scope, derive score series from immutable snapshots
    snap_scores_by_date: dict[date, list[Decimal]] = defaultdict(list)
    if scope != "overall" and scores:
        priv_ids = repository.list_private_tracker_ids(db, user_id)
        snaps = repository.list_standard_score_snapshots(
            db, user_id, [s.id for s in scores], priv_ids
        )
        score_date_map = {s.id: s.record_date for s in scores}
        t_id_set = set(t_ids)
        for snap in snaps:
            if snap.tracker_id in t_id_set and snap.score is not None:
                d = score_date_map.get(snap.daily_score_id)
                if d is not None:
                    # Normalize 0..10 snapshot score to 0..100 scale for chart parity
                    snap_scores_by_date[d].append(q2(snap.score * Decimal("10")))

    # Group dates into deterministic buckets
    buckets_dates: dict[str, tuple[date, date, list[date]]] = {}
    for d in iter_dates(start, end):
        bkey, bstart, bend = bucket_key_and_range(d, granularity, week_start_day)
        if bkey not in buckets_dates:
            buckets_dates[bkey] = (bstart, bend, [])
        buckets_dates[bkey][2].append(d)

    out_buckets: list[TrendBucketPoint] = []
    for bkey in sorted(buckets_dates.keys()):
        bstart, bend, bdates = buckets_dates[bkey]
        dist, sched_by_d, logged_by_d, _complete_by_d, _act, entry_total = _day_counts_for_dates(
            bdates, trackers, by_td, exempt_dates, score_by_date
        )

        # Bucket scores
        b_scores: list[Decimal] = []
        b_formula: str | None = None
        if scope == "overall":
            for d in bdates:
                sc = score_by_date.get(d)
                if sc is not None and sc.is_valid_day and sc.total_score is not None:
                    b_scores.append(sc.total_score)
                    b_formula = sc.formula_version
        else:
            for d in bdates:
                b_scores.extend(snap_scores_by_date.get(d, []))

        sched_non_ex = sum(1 for d in bdates if d not in exempt_dates and sched_by_d.get(d, 0) > 0)
        logged_sched = sum(
            1
            for d in bdates
            if d not in exempt_dates and sched_by_d.get(d, 0) > 0 and logged_by_d.get(d, 0) > 0
        )

        # Tracker-level metric & rating rollups
        metric_val: str | None = None
        has_data = dist.logged_days > 0
        is_explicit_zero = False
        avg_rating: str | None = None
        if scope == "tracker" and trackers:
            tid = trackers[0].id
            metric_vals: list[Decimal] = []
            rating_vals: list[Decimal] = []
            for d in bdates:
                s = by_td.get((tid, d))
                if s is None or s.entry_count == 0:
                    continue
                if s.aggregated_value is not None:
                    metric_vals.append(s.aggregated_value)
                if s.computed_rating is not None:
                    rating_vals.append(s.computed_rating)
            if metric_vals:
                rollup = rollup_numeric_values(metric_vals, metric_agg_mode or "sum", metric_unit)
                metric_val = fmt_dec(rollup.value)
                has_data = rollup.has_data
                is_explicit_zero = rollup.is_explicit_zero
            avg_rating = fmt_dec(decimal_mean(rating_vals))

        out_buckets.append(
            TrendBucketPoint(
                bucket_key=bkey,
                start_date=bstart,
                end_date=bend,
                total_days=dist.total_days,
                scheduled_days=sum(1 for d in bdates if sched_by_d.get(d, 0) > 0),
                logged_days=dist.logged_days,
                complete_days=dist.complete_days,
                partial_days=dist.partial_days,
                missed_days=dist.missed_days,
                exempt_days=dist.exempt_days,
                unlogged_days=dist.unlogged_days,
                not_scheduled_days=dist.not_scheduled_days,
                valid_score_days=dist.valid_score_days,
                insufficient_coverage_days=dist.insufficient_coverage_days,
                entry_count=entry_total,
                avg_score=fmt_dec(decimal_mean(b_scores)),
                coverage_pct=fmt_dec(pct(logged_sched, sched_non_ex)),
                completion_rate_pct=fmt_dec(pct(dist.complete_days, dist.logged_days)),
                metric_value=metric_val,
                metric_unit=metric_unit,
                metric_aggregation_mode=metric_agg_mode,
                has_data=has_data,
                is_explicit_zero=is_explicit_zero,
                avg_rating=avg_rating,
                formula_version=b_formula,
            )
        )

    return AnalyticsTrendsRead(
        from_date=start,
        to_date=end,
        granularity=granularity,
        week_start_day=week_start_day,
        timezone=tz,
        scope=scope,
        scope_id=scope_id,
        scope_name=scope_name,
        metric_unit=metric_unit,
        metric_aggregation_mode=metric_agg_mode,
        include_archived=include_archived,
        buckets=out_buckets,
    )


def get_breakdown(
    db: Session,
    user_id: uuid.UUID,
    *,
    from_date: date | None = None,
    to_date: date | None = None,
    include_archived: bool = False,
) -> AnalyticsBreakdownRead:
    tz, _ws, today = get_user_calendar_context(db, user_id)
    start, end = _resolve_date_range(
        today, from_date, to_date, "30d", max_days=MAX_DAILY_RANGE_DAYS
    )
    dates = list(iter_dates(start, end))

    trackers = repository.list_standard_trackers(db, user_id, include_archived=include_archived)
    t_ids = [t.id for t in trackers]
    primary_fields = repository.list_primary_fields(db, user_id, t_ids)
    ws_map = {w.id: w for w in repository.list_workspaces(db, user_id, include_archived=True)}
    cat_map = {c.id: c for c in repository.list_categories(db, user_id, include_archived=True)}

    summaries = repository.list_summaries_in_range(db, user_id, t_ids, start, end)
    _by_date, by_td = _index_summaries(summaries)
    flags = repository.list_daily_records_in_range(db, user_id, start, end)
    exempt_dates = {r.record_date for r in flags if r.is_rest_day or r.is_sick_or_travel_day}

    scores = repository.list_current_scores_in_range(db, user_id, start, end)
    priv_ids = repository.list_private_tracker_ids(db, user_id)
    snaps = repository.list_standard_score_snapshots(db, user_id, [s.id for s in scores], priv_ids)
    snap_scores_by_tracker: dict[uuid.UUID, list[Decimal]] = defaultdict(list)
    for snap in snaps:
        if snap.tracker_id is not None and snap.score is not None:
            snap_scores_by_tracker[snap.tracker_id].append(q2(snap.score * Decimal("10")))

    tracker_items: list[TrackerPerformanceItem] = []
    ws_accum: dict[uuid.UUID | None, list[TrackerPerformanceItem]] = defaultdict(list)
    cat_accum: dict[uuid.UUID | None, list[TrackerPerformanceItem]] = defaultdict(list)

    for t in trackers:
        pf: TrackerField | None = primary_fields.get(t.id)
        sched_d = 0
        logged_d = 0
        complete_d = 0
        partial_d = 0
        missed_d = 0
        exempt_d = 0
        unlogged_d = 0
        not_sched_d = 0
        entries_sum = 0
        metric_vals: list[Decimal] = []
        rating_vals: list[Decimal] = []
        t_active: set[date] = set()

        for d in dates:
            s = by_td.get((t.id, d))
            is_sched = s.is_scheduled if s is not None else is_tracker_scheduled(t.schedule_json, d)
            if d in exempt_dates or (s is not None and s.is_exempt):
                exempt_d += 1
                if s is not None and s.entry_count > 0:
                    t_active.add(d)
                    entries_sum += s.entry_count
                continue
            if is_sched:
                sched_d += 1
            if s is not None and s.entry_count > 0:
                logged_d += 1
                entries_sum += s.entry_count
                t_active.add(d)
                if s.status_kind == "complete":
                    complete_d += 1
                elif s.status_kind == "partial":
                    partial_d += 1
                elif s.status_kind == "missed":
                    missed_d += 1
                if s.aggregated_value is not None:
                    metric_vals.append(s.aggregated_value)
                if s.computed_rating is not None:
                    rating_vals.append(s.computed_rating)
            elif is_sched:
                unlogged_d += 1
            else:
                not_sched_d += 1

        rollup = rollup_numeric_values(
            metric_vals,
            pf.aggregation_mode if pf is not None else "count",
            pf.unit if pf is not None else None,
        )
        cur_st, long_st = compute_basic_streaks(dates, t_active, exempt_dates)
        ws = ws_map.get(t.workspace_id) if t.workspace_id else None
        cat = cat_map.get(t.category_id) if t.category_id else None

        item = TrackerPerformanceItem(
            tracker_id=t.id,
            name=t.name,
            icon=t.icon,
            color_token=t.color_token,
            workspace_id=t.workspace_id,
            workspace_name=ws.name if ws else "Standalone",
            category_id=t.category_id,
            category_name=cat.name if cat else "Uncategorized",
            tracking_mode=t.tracking_mode,
            entry_mode=t.entry_mode,
            is_archived=t.is_archived,
            scoring_enabled=t.scoring_enabled,
            primary_field_key=pf.field_key if pf else None,
            primary_field_type=pf.field_type if pf else None,
            primary_unit=pf.unit if pf else None,
            aggregation_mode=pf.aggregation_mode if pf else None,
            scheduled_days=sched_d,
            logged_days=logged_d,
            complete_days=complete_d,
            partial_days=partial_d,
            missed_days=missed_d,
            exempt_days=exempt_d,
            unlogged_days=unlogged_d,
            not_scheduled_days=not_sched_d,
            total_entries=entries_sum,
            coverage_pct=fmt_dec(pct(logged_d, sched_d)),
            completion_rate_pct=fmt_dec(pct(complete_d, logged_d)),
            metric_value=fmt_dec(rollup.value),
            is_explicit_zero=rollup.is_explicit_zero,
            avg_rating=fmt_dec(decimal_mean(rating_vals)),
            avg_score=fmt_dec(decimal_mean(snap_scores_by_tracker.get(t.id, []))),
            current_streak_days=cur_st,
            longest_streak_days=long_st,
        )
        tracker_items.append(item)
        ws_accum[t.workspace_id].append(item)
        cat_accum[t.category_id].append(item)

    def _build_group(
        gid: uuid.UUID | None,
        gname: str,
        color: str,
        items: list[TrackerPerformanceItem],
    ) -> GroupBreakdownItem:
        sched_sum = sum(i.scheduled_days for i in items)
        logged_sum = sum(i.logged_days for i in items)
        complete_sum = sum(i.complete_days for i in items)
        partial_sum = sum(i.partial_days for i in items)
        missed_sum = sum(i.missed_days for i in items)
        exempt_sum = sum(i.exempt_days for i in items)
        entries_total = sum(i.total_entries for i in items)
        all_scores: list[Decimal] = []
        for i in items:
            all_scores.extend(snap_scores_by_tracker.get(i.tracker_id, []))
        return GroupBreakdownItem(
            group_id=gid,
            name=gname,
            color_token=color,
            tracker_count=len(items),
            scheduled_tracker_days=sched_sum,
            logged_tracker_days=logged_sum,
            complete_tracker_days=complete_sum,
            partial_tracker_days=partial_sum,
            missed_tracker_days=missed_sum,
            exempt_tracker_days=exempt_sum,
            total_entries=entries_total,
            coverage_pct=fmt_dec(pct(logged_sum, sched_sum)),
            completion_rate_pct=fmt_dec(pct(complete_sum, logged_sum)),
            avg_score=fmt_dec(decimal_mean(all_scores)),
        )

    ws_items = [
        _build_group(
            wid,
            ws_map[wid].name if wid and wid in ws_map else "Standalone",
            ws_map[wid].color_token if wid and wid in ws_map else "slate",
            items,
        )
        for wid, items in sorted(
            ws_accum.items(),
            key=lambda kv: (kv[0] is None, ws_map[kv[0]].name if kv[0] and kv[0] in ws_map else ""),
        )
    ]
    cat_items = [
        _build_group(
            cid,
            cat_map[cid].name if cid and cid in cat_map else "Uncategorized",
            cat_map[cid].color_token if cid and cid in cat_map else "slate",
            items,
        )
        for cid, items in sorted(
            cat_accum.items(),
            key=lambda kv: (
                kv[0] is None,
                cat_map[kv[0]].name if kv[0] and kv[0] in cat_map else "",
            ),
        )
    ]

    return AnalyticsBreakdownRead(
        from_date=start,
        to_date=end,
        timezone=tz,
        include_archived=include_archived,
        workspaces=ws_items,
        categories=cat_items,
        trackers=tracker_items,
    )


def _summarize_window(
    db: Session,
    user_id: uuid.UUID,
    start: date,
    end: date,
    trackers: list[Tracker],
    primary_fields: dict[uuid.UUID, TrackerField],
    *,
    single_tracker_id: uuid.UUID | None,
) -> tuple[
    PeriodWindowSummary, dict[uuid.UUID, tuple[Decimal | None, Decimal | None, Decimal | None]]
]:
    dates = list(iter_dates(start, end))
    t_ids = [t.id for t in trackers]
    summaries = repository.list_summaries_in_range(db, user_id, t_ids, start, end)
    _by_date, by_td = _index_summaries(summaries)
    flags = repository.list_daily_records_in_range(db, user_id, start, end)
    exempt_dates = {r.record_date for r in flags if r.is_rest_day or r.is_sick_or_travel_day}
    scores = repository.list_current_scores_in_range(db, user_id, start, end)
    score_by_date = {s.record_date: s for s in scores}

    dist, sched_by_d, logged_by_d, _complete_by_d, _act, total_entries = _day_counts_for_dates(
        dates, trackers, by_td, exempt_dates, score_by_date
    )

    sched_non_ex = sum(1 for d in dates if d not in exempt_dates and sched_by_d.get(d, 0) > 0)
    logged_sched = sum(
        1
        for d in dates
        if d not in exempt_dates and sched_by_d.get(d, 0) > 0 and logged_by_d.get(d, 0) > 0
    )
    valid_scores = [s.total_score for s in scores if s.is_valid_day and s.total_score is not None]
    ref_sum = _reflection_summary(db, user_id, start, end)

    metric_value: str | None = None
    metric_unit: str | None = None
    avg_rating: str | None = None
    if single_tracker_id is not None:
        pf = primary_fields.get(single_tracker_id)
        mvals = [
            by_td[(single_tracker_id, d)].aggregated_value
            for d in dates
            if (single_tracker_id, d) in by_td
            and by_td[(single_tracker_id, d)].entry_count > 0
            and by_td[(single_tracker_id, d)].aggregated_value is not None
        ]
        non_null_mvals = [v for v in mvals if v is not None]
        if non_null_mvals:
            roll = rollup_numeric_values(
                non_null_mvals,
                pf.aggregation_mode if pf else "sum",
                pf.unit if pf else None,
            )
            metric_value = fmt_dec(roll.value)
            metric_unit = roll.unit
        rvals = [
            by_td[(single_tracker_id, d)].computed_rating
            for d in dates
            if (single_tracker_id, d) in by_td
            and by_td[(single_tracker_id, d)].computed_rating is not None
        ]
        avg_rating = fmt_dec(decimal_mean([v for v in rvals if v is not None]))

    per_tracker: dict[uuid.UUID, tuple[Decimal | None, Decimal | None, Decimal | None]] = {}
    for t in trackers:
        pf = primary_fields.get(t.id)
        t_sched = 0
        t_logged = 0
        t_comp = 0
        t_mvals: list[Decimal] = []
        for d in dates:
            s = by_td.get((t.id, d))
            if d in exempt_dates or (s is not None and s.is_exempt):
                continue
            is_sched = s.is_scheduled if s is not None else is_tracker_scheduled(t.schedule_json, d)
            if is_sched:
                t_sched += 1
            if s is not None and s.entry_count > 0:
                t_logged += 1
                if s.status_kind == "complete":
                    t_comp += 1
                if s.aggregated_value is not None:
                    t_mvals.append(s.aggregated_value)
        m_val: Decimal | None = None
        if t_mvals:
            m_val = rollup_numeric_values(
                t_mvals, pf.aggregation_mode if pf else "sum", pf.unit if pf else None
            ).value
        per_tracker[t.id] = (pct(t_logged, t_sched), pct(t_comp, t_logged), m_val)

    win = PeriodWindowSummary(
        from_date=start,
        to_date=end,
        total_days=len(dates),
        logged_days=dist.logged_days,
        complete_days=dist.complete_days,
        exempt_days=dist.exempt_days,
        valid_score_days=dist.valid_score_days,
        total_entries=total_entries,
        avg_score=fmt_dec(decimal_mean(valid_scores)),
        coverage_pct=fmt_dec(pct(logged_sched, sched_non_ex)),
        completion_rate_pct=fmt_dec(pct(dist.complete_days, dist.logged_days)),
        metric_value=metric_value,
        metric_unit=metric_unit,
        avg_rating=avg_rating,
        avg_mood=ref_sum.avg_mood,
        avg_energy=ref_sum.avg_energy,
    )
    return win, per_tracker


def get_comparison(
    db: Session,
    user_id: uuid.UUID,
    *,
    preset: str = "wow",
    period_a_from: date | None = None,
    period_a_to: date | None = None,
    period_b_from: date | None = None,
    period_b_to: date | None = None,
    tracker_id: uuid.UUID | None = None,
    workspace_id: uuid.UUID | None = None,
    category_id: uuid.UUID | None = None,
    include_archived: bool = False,
) -> AnalyticsCompareRead:
    tz, _ws, today = get_user_calendar_context(db, user_id)
    if all(x is not None for x in (period_a_from, period_a_to, period_b_from, period_b_to)):
        a_start, a_end = _resolve_date_range(
            today, period_a_from, period_a_to, None, max_days=MAX_DAILY_RANGE_DAYS
        )
        b_start, b_end = _resolve_date_range(
            today, period_b_from, period_b_to, None, max_days=MAX_DAILY_RANGE_DAYS
        )
    elif preset == "mom":
        b_end = today
        b_start = today - timedelta(days=29)
        a_end = b_start - timedelta(days=1)
        a_start = a_end - timedelta(days=29)
    elif preset == "qoq":
        b_end = today
        b_start = today - timedelta(days=89)
        a_end = b_start - timedelta(days=1)
        a_start = a_end - timedelta(days=89)
    else:  # wow
        b_end = today
        b_start = today - timedelta(days=6)
        a_end = b_start - timedelta(days=1)
        a_start = a_end - timedelta(days=6)

    all_std = repository.list_standard_trackers(db, user_id, include_archived=include_archived)
    trackers = all_std
    scope: Literal["overall", "tracker", "workspace", "category"] = "overall"
    scope_id: uuid.UUID | None = None
    scope_name: str | None = None
    single_tid: uuid.UUID | None = None

    if tracker_id is not None:
        t = _assert_standard_tracker_if_provided(db, user_id, tracker_id)
        trackers = [t]
        scope = "tracker"
        scope_id = t.id
        scope_name = t.name
        single_tid = t.id
    elif category_id is not None:
        cats = {c.id: c for c in repository.list_categories(db, user_id, include_archived=True)}
        cat = cats.get(category_id)
        if cat is None:
            raise AppError(
                status_code=status.HTTP_404_NOT_FOUND,
                code="CATEGORY_NOT_FOUND",
                message="Category not found.",
            )
        scope = "category"
        scope_id = cat.id
        scope_name = cat.name
        trackers = [t for t in all_std if t.category_id == category_id]
    elif workspace_id is not None:
        wss = {w.id: w for w in repository.list_workspaces(db, user_id, include_archived=True)}
        ws = wss.get(workspace_id)
        if ws is None:
            raise AppError(
                status_code=status.HTTP_404_NOT_FOUND,
                code="WORKSPACE_NOT_FOUND",
                message="Workspace not found.",
            )
        scope = "workspace"
        scope_id = ws.id
        scope_name = ws.name
        trackers = [t for t in all_std if t.workspace_id == workspace_id]

    primary_fields = repository.list_primary_fields(db, user_id, [t.id for t in trackers])
    win_a, map_a = _summarize_window(
        db, user_id, a_start, a_end, trackers, primary_fields, single_tracker_id=single_tid
    )
    win_b, map_b = _summarize_window(
        db, user_id, b_start, b_end, trackers, primary_fields, single_tracker_id=single_tid
    )

    def _dec_or_none(val: str | None) -> Decimal | None:
        return Decimal(val) if val is not None else None

    raw_deltas = [
        compare_values(
            "avg_score",
            "Average Score",
            _dec_or_none(win_a.avg_score),
            _dec_or_none(win_b.avg_score),
        ),
        compare_values(
            "coverage_pct",
            "Coverage",
            _dec_or_none(win_a.coverage_pct),
            _dec_or_none(win_b.coverage_pct),
            "%",
        ),
        compare_values(
            "completion_rate_pct",
            "Completion Rate",
            _dec_or_none(win_a.completion_rate_pct),
            _dec_or_none(win_b.completion_rate_pct),
            "%",
        ),
        compare_values(
            "total_entries",
            "Entries Logged",
            Decimal(win_a.total_entries),
            Decimal(win_b.total_entries),
        ),
        compare_values(
            "avg_mood", "Avg Mood", _dec_or_none(win_a.avg_mood), _dec_or_none(win_b.avg_mood)
        ),
        compare_values(
            "avg_energy",
            "Avg Energy",
            _dec_or_none(win_a.avg_energy),
            _dec_or_none(win_b.avg_energy),
        ),
    ]
    if single_tid is not None:
        raw_deltas.append(
            compare_values(
                "metric_value",
                "Primary Metric",
                _dec_or_none(win_a.metric_value),
                _dec_or_none(win_b.metric_value),
                win_b.metric_unit or win_a.metric_unit,
            )
        )

    deltas = [
        ComparisonDeltaItem(
            metric_key=d.metric_key,
            label=d.label,
            unit=d.unit,
            period_a=fmt_dec(d.period_a),
            period_b=fmt_dec(d.period_b),
            delta=fmt_dec(d.delta),
            pct_change=fmt_dec(d.pct_change),
            direction=d.direction,
        )
        for d in raw_deltas
    ]

    t_deltas: list[TrackerDeltaItem] = []
    for t in trackers:
        pf = primary_fields.get(t.id)
        cov_a, comp_a, met_a = map_a.get(t.id, (None, None, None))
        cov_b, comp_b, met_b = map_b.get(t.id, (None, None, None))
        cov_cmp = compare_values("cov", "Coverage", cov_a, cov_b, "%")
        comp_cmp = compare_values("comp", "Completion", comp_a, comp_b, "%")
        met_cmp = compare_values("met", "Metric", met_a, met_b, pf.unit if pf else None)
        t_deltas.append(
            TrackerDeltaItem(
                tracker_id=t.id,
                name=t.name,
                color_token=t.color_token,
                primary_unit=pf.unit if pf else None,
                period_a_coverage_pct=fmt_dec(cov_a),
                period_b_coverage_pct=fmt_dec(cov_b),
                coverage_delta=fmt_dec(cov_cmp.delta),
                period_a_completion_pct=fmt_dec(comp_a),
                period_b_completion_pct=fmt_dec(comp_b),
                completion_delta=fmt_dec(comp_cmp.delta),
                period_a_metric=fmt_dec(met_a),
                period_b_metric=fmt_dec(met_b),
                metric_delta=fmt_dec(met_cmp.delta),
            )
        )

    return AnalyticsCompareRead(
        scope=scope,
        scope_id=scope_id,
        scope_name=scope_name,
        timezone=tz,
        period_a=win_a,
        period_b=win_b,
        deltas=deltas,
        tracker_deltas=t_deltas,
    )


def _eval_to_read(
    opt_x: CorrelationSeriesOption,
    opt_y: CorrelationSeriesOption,
    res: CorrelationResult,
    *,
    include_points: bool,
) -> CorrelationEvaluationRead:
    pts = (
        [
            CorrelationPoint(record_date=d, x=fmt_dec(vx) or "0.00", y=fmt_dec(vy) or "0.00")
            for d, vx, vy in res.paired_points
        ]
        if include_points
        else []
    )
    return CorrelationEvaluationRead(
        series_x_key=opt_x.key,
        series_x_label=opt_x.label,
        series_x_unit=opt_x.unit,
        series_y_key=opt_y.key,
        series_y_label=opt_y.label,
        series_y_unit=opt_y.unit,
        status=res.status,
        sample_size=res.sample_size,
        min_required=res.min_required,
        date_from=res.date_from,
        date_to=res.date_to,
        pearson_r=fmt_dec(res.pearson_r, places=4),
        strength=res.strength,
        direction=res.direction,
        message=res.message,
        causation_disclaimer=res.causation_disclaimer,
        points=pts,
    )


def get_correlations(
    db: Session,
    user_id: uuid.UUID,
    *,
    from_date: date | None = None,
    to_date: date | None = None,
    series_x: str | None = None,
    series_y: str | None = None,
    include_archived: bool = False,
) -> AnalyticsCorrelationsRead:
    tz, _ws, today = get_user_calendar_context(db, user_id)
    start, end = _resolve_date_range(
        today, from_date, to_date, "90d", max_days=MAX_DAILY_RANGE_DAYS
    )

    trackers = repository.list_standard_trackers(db, user_id, include_archived=include_archived)
    t_ids = [t.id for t in trackers]
    primary_fields = repository.list_primary_fields(db, user_id, t_ids)
    summaries = repository.list_summaries_in_range(db, user_id, t_ids, start, end)
    scores = repository.list_current_scores_in_range(db, user_id, start, end)
    reflections = repository.list_reflections_in_range(
        db,
        user_id,
        period_type="daily",
        from_key=start.isoformat(),
        to_key=end.isoformat(),
    )

    # Validate explicit private tracker series key request upfront
    for req_key in (series_x, series_y):
        if req_key and (
            req_key.startswith("tracker_metric:") or req_key.startswith("tracker_rating:")
        ):
            raw_tid = req_key.split(":", 1)[1]
            try:
                tid = uuid.UUID(raw_tid)
            except ValueError as exc:
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="INVALID_SERIES_KEY",
                    message=f"Invalid tracker series key '{req_key}'.",
                ) from exc
            _assert_standard_tracker_if_provided(db, user_id, tid)

    # Build available compatible numeric series catalog
    options: list[CorrelationSeriesOption] = [
        CorrelationSeriesOption(
            key="overall:daily_score", label="Daily Performance Score", kind="overall", unit="pts"
        ),
        CorrelationSeriesOption(
            key="overall:coverage_pct", label="Daily Coverage %", kind="overall", unit="%"
        ),
        CorrelationSeriesOption(
            key="reflection:mood_rating",
            label="Reflection Mood (1–5)",
            kind="reflection",
            unit="1-5",
        ),
        CorrelationSeriesOption(
            key="reflection:energy_rating",
            label="Reflection Energy (1–5)",
            kind="reflection",
            unit="1-5",
        ),
    ]
    series_values: dict[str, dict[date, Decimal | None]] = {
        "overall:daily_score": {
            s.record_date: s.total_score
            for s in scores
            if s.is_valid_day and s.total_score is not None
        },
        "overall:coverage_pct": {s.record_date: s.coverage_pct for s in scores},
        "reflection:mood_rating": {
            date.fromisoformat(r.period_key): Decimal(r.mood_rating)
            for r in reflections
            if r.mood_rating is not None
        },
        "reflection:energy_rating": {
            date.fromisoformat(r.period_key): Decimal(r.energy_rating)
            for r in reflections
            if r.energy_rating is not None
        },
    }

    by_tracker_sums: dict[uuid.UUID, list[TrackerDailySummary]] = defaultdict(list)
    for s in summaries:
        if s.entry_count > 0:
            by_tracker_sums[s.tracker_id].append(s)

    for t in trackers:
        pf = primary_fields.get(t.id)
        if pf is not None and pf.field_type in NUMERIC_FIELD_TYPES:
            key = f"tracker_metric:{t.id}"
            options.append(
                CorrelationSeriesOption(
                    key=key,
                    label=f"{t.name} ({pf.label})",
                    kind="tracker_metric",
                    unit=pf.unit,
                    tracker_id=t.id,
                )
            )
            series_values[key] = {
                s.record_date: s.aggregated_value
                for s in by_tracker_sums.get(t.id, [])
                if s.aggregated_value is not None
            }
        if t.rating_enabled:
            rkey = f"tracker_rating:{t.id}"
            options.append(
                CorrelationSeriesOption(
                    key=rkey,
                    label=f"{t.name} (Rating)",
                    kind="tracker_rating",
                    unit="rating",
                    tracker_id=t.id,
                )
            )
            series_values[rkey] = {
                s.record_date: s.computed_rating
                for s in by_tracker_sums.get(t.id, [])
                if s.computed_rating is not None
            }

    opt_map = {o.key: o for o in options}
    selected: CorrelationEvaluationRead | None = None
    if series_x and series_y:
        opt_x = opt_map.get(series_x)
        opt_y = opt_map.get(series_y)
        if opt_x is None or opt_y is None:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="INVALID_SERIES_KEY",
                message="Selected correlation series is not available or incompatible.",
            )
        if series_x == series_y:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="INVALID_SERIES_KEY",
                message="Select two different series for correlation analysis.",
            )
        res = compute_pearson_correlation(
            series_values.get(series_x, {}),
            series_values.get(series_y, {}),
            min_samples=MIN_CORRELATION_SAMPLES,
        )
        selected = _eval_to_read(opt_x, opt_y, res, include_points=True)

    # Discovered relationships against daily score (capped for crisp UI)
    discovered: list[CorrelationEvaluationRead] = []
    score_opt = opt_map["overall:daily_score"]
    score_series = series_values["overall:daily_score"]
    for opt in options:
        if opt.key in ("overall:daily_score", "overall:coverage_pct"):
            continue
        res = compute_pearson_correlation(
            series_values.get(opt.key, {}),
            score_series,
            min_samples=MIN_CORRELATION_SAMPLES,
        )
        discovered.append(_eval_to_read(opt, score_opt, res, include_points=False))

    discovered.sort(
        key=lambda r: (
            0 if r.status == "computed" else 1,
            -abs(Decimal(r.pearson_r)) if r.pearson_r is not None else Decimal("0"),
            -r.sample_size,
            r.series_x_label,
        )
    )

    return AnalyticsCorrelationsRead(
        from_date=start,
        to_date=end,
        timezone=tz,
        min_required_samples=MIN_CORRELATION_SAMPLES,
        causation_disclaimer=CAUSATION_DISCLAIMER,
        available_series=options,
        selected=selected,
        discovered=discovered[:12],
    )
