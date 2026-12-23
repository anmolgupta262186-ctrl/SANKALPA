"""Domain service for decoupled, idempotent, append-only Gamification (M5)."""

import re
import uuid
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.timezones import utc_now
from app.modules.calendar.summary_service import get_user_calendar_context
from app.modules.gamification import repository
from app.modules.gamification.models import GamificationEvent
from app.modules.gamification.rules import (
    ACHIEVEMENT_DEFINITIONS,
    ALL_CATALOG_DEFINITIONS,
    CATALOG_BY_CODE,
    MILESTONE_DEFINITIONS,
    STREAK_BONUS_TIERS,
    XP_DAILY_LOG,
    XP_DAILY_REFLECTION,
    XP_DAILY_VALID,
    XP_MONTHLY_REFLECTION,
    XP_WEEKLY_REFLECTION,
    compute_level_progress,
    compute_perf_xp,
    compute_streak_metrics,
)
from app.modules.gamification.schemas import (
    AchievementItemRead,
    AchievementsCatalogRead,
    DailyXpPoint,
    GamificationDashboardSummary,
    GamificationEventRead,
    GamificationHistoryRead,
    GamificationProfileRead,
    GamificationSyncResponse,
)

_DAILY_KEY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_WEEKLY_KEY_RE = re.compile(r"^(\d{4})-W(\d{2})$")
_MONTHLY_KEY_RE = re.compile(r"^(\d{4})-(\d{2})$")


def _parse_period_date(period_type: str, period_key: str, fallback: date) -> date:
    if period_type == "daily" and _DAILY_KEY_RE.match(period_key):
        try:
            return date.fromisoformat(period_key)
        except ValueError:
            return fallback
    if period_type == "weekly":
        m = _WEEKLY_KEY_RE.match(period_key)
        if m:
            try:
                return date.fromisocalendar(int(m.group(1)), int(m.group(2)), 1)
            except ValueError:
                return fallback
    if period_type == "monthly":
        m = _MONTHLY_KEY_RE.match(period_key)
        if m:
            try:
                return date(int(m.group(1)), int(m.group(2)), 1)
            except ValueError:
                return fallback
    return fallback


def _event_title(code: str, metadata: dict[str, Any] | None) -> str | None:
    if metadata and isinstance(metadata.get("title"), str):
        return str(metadata["title"])
    defn = CATALOG_BY_CODE.get(code)
    if defn is not None:
        return defn.title
    if code.startswith("daily_log:"):
        return "Daily Activity Logged"
    if code.startswith("daily_valid:"):
        return "Valid Score Day"
    if code.startswith("daily_perf:"):
        return "Daily Performance Bonus"
    if code.startswith("daily_reflect:"):
        return "Daily Reflection"
    if code.startswith("weekly_reflect:"):
        return "Weekly Reflection"
    if code.startswith("monthly_reflect:"):
        return "Monthly Reflection"
    return None


def _to_event_read(row: GamificationEvent) -> GamificationEventRead:
    return GamificationEventRead(
        id=row.id,
        record_date=row.record_date,
        event_type=row.event_type,  # type: ignore[arg-type]
        code=row.code,
        title=_event_title(row.code, row.metadata_json),
        xp_delta=row.xp_delta,
        metadata_json=dict(row.metadata_json) if row.metadata_json is not None else None,
        created_at_utc=row.created_at_utc,
    )


def _grant_event_if_absent(
    db: Session,
    user_id: uuid.UUID,
    *,
    record_date: date,
    event_type: str,
    code: str,
    xp_delta: int,
    metadata_json: dict[str, Any] | None = None,
) -> GamificationEvent | None:
    """Insert an idempotent XP event inside a savepoint. Never aborts caller transaction."""
    if xp_delta < 0:
        return None
    if repository.get_event_by_code(db, user_id, code) is not None:
        return None
    row = GamificationEvent(
        id=uuid.uuid4(),
        user_id=user_id,
        record_date=record_date,
        event_type=event_type,
        code=code,
        xp_delta=xp_delta,
        metadata_json=metadata_json,
        created_at_utc=utc_now(),
    )
    try:
        with db.begin_nested():
            db.add(row)
            db.flush()
    except IntegrityError:
        return None
    return row


def _collect_metrics(
    db: Session,
    user_id: uuid.UUID,
) -> tuple[date, set[date], set[date], dict[str, int], int, int, int, int, int]:
    _tz, _ws, today = get_user_calendar_context(db, user_id)
    active_dates = repository.list_standard_active_dates(db, user_id)
    exempt_dates = repository.list_exempt_dates(db, user_id)
    valid_scores = repository.list_valid_scores(db, user_id)
    reflections = repository.list_reflections(db, user_id)

    streak = compute_streak_metrics(today, active_dates, exempt_dates)
    best_score_int = 0
    for sc in valid_scores:
        if sc.total_score is not None:
            best_score_int = max(best_score_int, int(sc.total_score))

    weekly_refs = sum(1 for r in reflections if r.period_type == "weekly")
    monthly_refs = sum(1 for r in reflections if r.period_type == "monthly")
    honesty_checks = sum(1 for r in reflections if r.honesty_check_completed)

    metrics = {
        "active_days": len(active_dates),
        "valid_days": len(valid_scores),
        "streak_days": max(streak.current_streak_days, streak.longest_streak_days),
        "best_score": best_score_int,
        "reflections_total": len(reflections),
        "weekly_reflections": weekly_refs,
        "monthly_reflections": monthly_refs,
        "honesty_checks": honesty_checks,
    }
    return (
        today,
        active_dates,
        exempt_dates,
        metrics,
        streak.current_streak_days,
        streak.longest_streak_days,
        streak.grace_tokens_available,
        streak.grace_days_used_last_7d,
        len(valid_scores),
    )


def _evaluate_catalog_unlocks(
    db: Session,
    user_id: uuid.UUID,
    event_date: date,
) -> list[GamificationEvent]:
    if not repository.get_gamification_enabled(db, user_id):
        return []
    (
        _today,
        _active,
        _exempt,
        metrics,
        _cur_s,
        _long_s,
        _grace_avail,
        _grace_used,
        _valid_cnt,
    ) = _collect_metrics(db, user_id)

    granted: list[GamificationEvent] = []
    for defn in ALL_CATALOG_DEFINITIONS:
        if metrics.get(defn.metric_key, 0) >= defn.target_value:
            created = _grant_event_if_absent(
                db,
                user_id,
                record_date=event_date,
                event_type=defn.event_type,
                code=defn.code,
                xp_delta=defn.xp_delta,
                metadata_json={"title": defn.title, "category": defn.category},
            )
            if created is not None:
                granted.append(created)
    return granted


def on_standard_entry_logged(
    db: Session,
    user_id: uuid.UUID,
    record_date: date,
) -> None:
    """Transactional hook for standard (non-private) tracker entry creation (caller owns tx)."""
    if not repository.get_gamification_enabled(db, user_id):
        return
    _grant_event_if_absent(
        db,
        user_id,
        record_date=record_date,
        event_type="daily_xp",
        code=f"daily_log:{record_date.isoformat()}",
        xp_delta=XP_DAILY_LOG,
        metadata_json={"title": "Daily Activity Logged"},
    )
    _evaluate_catalog_unlocks(db, user_id, record_date)


def on_valid_score_persisted(
    db: Session,
    user_id: uuid.UUID,
    record_date: date,
    total_score: Decimal | None,
) -> None:
    """Transactional hook called when a valid daily score snapshot is persisted (caller owns tx)."""
    if not repository.get_gamification_enabled(db, user_id):
        return
    _grant_event_if_absent(
        db,
        user_id,
        record_date=record_date,
        event_type="daily_xp",
        code=f"daily_valid:{record_date.isoformat()}",
        xp_delta=XP_DAILY_VALID,
        metadata_json={"title": "Valid Score Day"},
    )
    perf_xp = compute_perf_xp(total_score)
    if perf_xp > 0:
        _grant_event_if_absent(
            db,
            user_id,
            record_date=record_date,
            event_type="daily_xp",
            code=f"daily_perf:{record_date.isoformat()}",
            xp_delta=perf_xp,
            metadata_json={
                "title": "Daily Performance Bonus",
                "score": f"{total_score:.2f}" if total_score is not None else None,
            },
        )
    _evaluate_catalog_unlocks(db, user_id, record_date)


def _has_reflection_content(row: Any) -> bool:
    """Return True only when a reflection contains real user input (blocks empty-save XP)."""
    if row.mood_rating is not None or row.energy_rating is not None:
        return True
    if bool(row.honesty_check_completed):
        return True
    for attr in ("wins_text", "friction_text", "next_focus_text", "freeform_markdown"):
        val = getattr(row, attr, None)
        if isinstance(val, str) and val.strip():
            return True
    return False


def on_reflection_saved(
    db: Session,
    user_id: uuid.UUID,
    period_type: str,
    period_key: str,
    reflection: Any | None = None,
) -> None:
    """Transactional hook called after a core reflection upsert (caller owns tx)."""
    if not repository.get_gamification_enabled(db, user_id):
        return
    if reflection is not None and not _has_reflection_content(reflection):
        return
    _tz, _ws, today = get_user_calendar_context(db, user_id)
    ev_date = _parse_period_date(period_type, period_key, today)
    if period_type == "daily":
        code = f"daily_reflect:{period_key}"
        xp = XP_DAILY_REFLECTION
        title = "Daily Reflection"
    elif period_type == "weekly":
        code = f"weekly_reflect:{period_key}"
        xp = XP_WEEKLY_REFLECTION
        title = "Weekly Reflection"
    else:
        code = f"monthly_reflect:{period_key}"
        xp = XP_MONTHLY_REFLECTION
        title = "Monthly Reflection"

    _grant_event_if_absent(
        db,
        user_id,
        record_date=ev_date,
        event_type="daily_xp",
        code=code,
        xp_delta=xp,
        metadata_json={"title": title, "period_type": period_type, "period_key": period_key},
    )
    _evaluate_catalog_unlocks(db, user_id, ev_date)


def sync_rewards(db: Session, user_id: uuid.UUID) -> GamificationSyncResponse:
    """Idempotently backfill eligible rewards from historical standard records."""
    enabled = repository.get_gamification_enabled(db, user_id)
    granted: list[GamificationEvent] = []
    if enabled:
        _tz, _ws, today = get_user_calendar_context(db, user_id)
        active_dates = sorted(repository.list_standard_active_dates(db, user_id))
        for d in active_dates:
            ev = _grant_event_if_absent(
                db,
                user_id,
                record_date=d,
                event_type="daily_xp",
                code=f"daily_log:{d.isoformat()}",
                xp_delta=XP_DAILY_LOG,
                metadata_json={"title": "Daily Activity Logged"},
            )
            if ev is not None:
                granted.append(ev)

        for sc in repository.list_valid_scores(db, user_id):
            ev_v = _grant_event_if_absent(
                db,
                user_id,
                record_date=sc.record_date,
                event_type="daily_xp",
                code=f"daily_valid:{sc.record_date.isoformat()}",
                xp_delta=XP_DAILY_VALID,
                metadata_json={"title": "Valid Score Day"},
            )
            if ev_v is not None:
                granted.append(ev_v)
            perf_xp = compute_perf_xp(sc.total_score)
            if perf_xp > 0:
                ev_p = _grant_event_if_absent(
                    db,
                    user_id,
                    record_date=sc.record_date,
                    event_type="daily_xp",
                    code=f"daily_perf:{sc.record_date.isoformat()}",
                    xp_delta=perf_xp,
                    metadata_json={
                        "title": "Daily Performance Bonus",
                        "score": f"{sc.total_score:.2f}" if sc.total_score is not None else None,
                    },
                )
                if ev_p is not None:
                    granted.append(ev_p)

        for r in repository.list_reflections(db, user_id):
            if not _has_reflection_content(r):
                continue
            ev_date = _parse_period_date(r.period_type, r.period_key, today)
            if r.period_type == "daily":
                code, xp, title = (
                    f"daily_reflect:{r.period_key}",
                    XP_DAILY_REFLECTION,
                    "Daily Reflection",
                )
            elif r.period_type == "weekly":
                code, xp, title = (
                    f"weekly_reflect:{r.period_key}",
                    XP_WEEKLY_REFLECTION,
                    "Weekly Reflection",
                )
            else:
                code, xp, title = (
                    f"monthly_reflect:{r.period_key}",
                    XP_MONTHLY_REFLECTION,
                    "Monthly Reflection",
                )
            ev_r = _grant_event_if_absent(
                db,
                user_id,
                record_date=ev_date,
                event_type="daily_xp",
                code=code,
                xp_delta=xp,
                metadata_json={
                    "title": title,
                    "period_type": r.period_type,
                    "period_key": r.period_key,
                },
            )
            if ev_r is not None:
                granted.append(ev_r)

        anchor_date = active_dates[-1] if active_dates else today
        granted.extend(_evaluate_catalog_unlocks(db, user_id, anchor_date))
        db.commit()

    profile = get_profile(db, user_id)
    return GamificationSyncResponse(
        gamification_enabled=enabled,
        newly_granted_count=len(granted),
        newly_granted_xp=sum(g.xp_delta for g in granted),
        newly_granted_codes=[g.code for g in granted],
        profile=profile,
    )


def get_profile(db: Session, user_id: uuid.UUID) -> GamificationProfileRead:
    """Read-only gamification profile (never mutates DB on GET)."""
    enabled = repository.get_gamification_enabled(db, user_id)
    total_xp = repository.get_total_xp(db, user_id)
    lvl = compute_level_progress(total_xp)
    (
        today,
        active_dates,
        _exempt,
        metrics,
        cur_streak,
        long_streak,
        grace_avail,
        grace_used,
        valid_days_total,
    ) = _collect_metrics(db, user_id)

    unlocks = {e.code: e for e in repository.list_all_unlock_events(db, user_id)}
    unlocked_ach = sum(1 for d in ACHIEVEMENT_DEFINITIONS if d.code in unlocks)

    start_30 = today - timedelta(days=29)
    xp_map = dict(repository.list_daily_xp_series(db, user_id, start_30, today))
    daily_xp_30d: list[DailyXpPoint] = []
    cur = start_30
    while cur <= today:
        daily_xp_30d.append(DailyXpPoint(record_date=cur, xp=xp_map.get(cur, 0)))
        cur += timedelta(days=1)

    recent = repository.list_events(db, user_id, limit=15, offset=0)
    return GamificationProfileRead(
        gamification_enabled=enabled,
        total_xp=total_xp,
        level=lvl.level,
        current_level_xp=lvl.current_level_xp,
        xp_for_next_level=lvl.xp_for_next_level,
        progress_pct=f"{lvl.progress_pct:.2f}",
        current_streak_days=cur_streak,
        longest_streak_days=long_streak,
        grace_tokens_available=grace_avail,
        grace_days_used_last_7d=grace_used,
        active_days_total=len(active_dates),
        valid_score_days_total=valid_days_total,
        reflections_total=metrics["reflections_total"],
        unlocked_achievements=unlocked_ach,
        total_achievements=len(ACHIEVEMENT_DEFINITIONS),
        daily_xp_30d=daily_xp_30d,
        recent_events=[_to_event_read(e) for e in recent],
    )


def get_history(
    db: Session,
    user_id: uuid.UUID,
    *,
    event_type: str | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
    limit: int = 50,
    offset: int = 0,
) -> GamificationHistoryRead:
    total = repository.count_events(
        db, user_id, event_type=event_type, from_date=from_date, to_date=to_date
    )
    rows = repository.list_events(
        db,
        user_id,
        event_type=event_type,
        from_date=from_date,
        to_date=to_date,
        limit=limit,
        offset=offset,
    )
    return GamificationHistoryRead(
        total_count=total,
        limit=limit,
        offset=offset,
        items=[_to_event_read(r) for r in rows],
    )


def get_achievements_catalog(db: Session, user_id: uuid.UUID) -> AchievementsCatalogRead:
    (
        _today,
        _active,
        _exempt,
        metrics,
        _cur_s,
        _long_s,
        _grace_avail,
        _grace_used,
        _valid_cnt,
    ) = _collect_metrics(db, user_id)
    unlocks = {e.code: e for e in repository.list_all_unlock_events(db, user_id)}
    items: list[AchievementItemRead] = []
    unlocked_count = 0
    ordered = ACHIEVEMENT_DEFINITIONS + MILESTONE_DEFINITIONS + STREAK_BONUS_TIERS
    for defn in ordered:
        ev = unlocks.get(defn.code)
        is_unlocked = ev is not None
        if is_unlocked:
            unlocked_count += 1
        cur_val = min(defn.target_value, metrics.get(defn.metric_key, 0))
        if is_unlocked:
            cur_val = defn.target_value
        pct_dec = (
            (Decimal(cur_val) / Decimal(defn.target_value)) * Decimal("100")
            if defn.target_value > 0
            else Decimal("0")
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        items.append(
            AchievementItemRead(
                code=defn.code,
                category=defn.category,
                title=defn.title,
                description=defn.description,
                xp_reward=defn.xp_delta,
                unlocked=is_unlocked,
                unlocked_at_date=ev.record_date if ev else None,
                unlocked_at_utc=ev.created_at_utc if ev else None,
                progress_current=cur_val,
                progress_target=defn.target_value,
                progress_pct=f"{pct_dec:.2f}",
            )
        )
    return AchievementsCatalogRead(
        unlocked_count=unlocked_count,
        total_count=len(items),
        items=items,
    )


def get_dashboard_summary(db: Session, user_id: uuid.UUID) -> GamificationDashboardSummary:
    """Compact summary for Dashboard batched today read (module public boundary)."""
    prof = get_profile(db, user_id)
    return GamificationDashboardSummary(
        gamification_enabled=prof.gamification_enabled,
        level=prof.level,
        total_xp=prof.total_xp,
        current_level_xp=prof.current_level_xp,
        xp_for_next_level=prof.xp_for_next_level,
        progress_pct=prof.progress_pct,
        unlocked_achievements=prof.unlocked_achievements,
        total_achievements=prof.total_achievements,
        grace_tokens_available=prof.grace_tokens_available,
        longest_streak_days=prof.longest_streak_days,
    )
