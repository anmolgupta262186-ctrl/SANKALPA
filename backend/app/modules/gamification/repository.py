"""Repository queries for gamification events & read-only reward inputs (user_id isolated)."""

import uuid
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.daily_record import DailyRecord
from app.modules.calendar.models import TrackerDailySummary
from app.modules.gamification.models import GamificationEvent
from app.modules.reflections.models import Reflection
from app.modules.scoring.models import DailyScore
from app.modules.settings.models import UserSettings
from app.modules.trackers.models import Tracker


def get_gamification_enabled(db: Session, user_id: uuid.UUID) -> bool:
    row = db.scalar(
        select(UserSettings.gamification_enabled).where(UserSettings.user_id == user_id)
    )
    return True if row is None else bool(row)


def get_event_by_code(db: Session, user_id: uuid.UUID, code: str) -> GamificationEvent | None:
    return db.scalar(
        select(GamificationEvent).where(
            GamificationEvent.user_id == user_id,
            GamificationEvent.code == code,
        )
    )


def list_existing_codes(db: Session, user_id: uuid.UUID) -> set[str]:
    return set(
        db.scalars(select(GamificationEvent.code).where(GamificationEvent.user_id == user_id)).all()
    )


def get_total_xp(db: Session, user_id: uuid.UUID) -> int:
    total = db.scalar(
        select(func.coalesce(func.sum(GamificationEvent.xp_delta), 0)).where(
            GamificationEvent.user_id == user_id
        )
    )
    return int(total or 0)


def list_events(
    db: Session,
    user_id: uuid.UUID,
    *,
    event_type: str | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[GamificationEvent]:
    stmt = select(GamificationEvent).where(GamificationEvent.user_id == user_id)
    if event_type is not None:
        stmt = stmt.where(GamificationEvent.event_type == event_type)
    if from_date is not None:
        stmt = stmt.where(GamificationEvent.record_date >= from_date)
    if to_date is not None:
        stmt = stmt.where(GamificationEvent.record_date <= to_date)
    return list(
        db.scalars(
            stmt.order_by(
                GamificationEvent.record_date.desc(),
                GamificationEvent.created_at_utc.desc(),
            )
            .limit(limit)
            .offset(offset)
        ).all()
    )


def count_events(
    db: Session,
    user_id: uuid.UUID,
    *,
    event_type: str | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
) -> int:
    stmt = select(func.count(GamificationEvent.id)).where(GamificationEvent.user_id == user_id)
    if event_type is not None:
        stmt = stmt.where(GamificationEvent.event_type == event_type)
    if from_date is not None:
        stmt = stmt.where(GamificationEvent.record_date >= from_date)
    if to_date is not None:
        stmt = stmt.where(GamificationEvent.record_date <= to_date)
    return int(db.scalar(stmt) or 0)


def list_all_unlock_events(db: Session, user_id: uuid.UUID) -> list[GamificationEvent]:
    return list(
        db.scalars(
            select(GamificationEvent).where(
                GamificationEvent.user_id == user_id,
                GamificationEvent.event_type.in_(
                    ("achievement", "milestone_bonus", "streak_bonus")
                ),
            )
        ).all()
    )


def list_daily_xp_series(
    db: Session,
    user_id: uuid.UUID,
    from_date: date,
    to_date: date,
) -> list[tuple[date, int]]:
    rows = db.execute(
        select(
            GamificationEvent.record_date,
            func.coalesce(func.sum(GamificationEvent.xp_delta), 0),
        )
        .where(
            GamificationEvent.user_id == user_id,
            GamificationEvent.record_date >= from_date,
            GamificationEvent.record_date <= to_date,
        )
        .group_by(GamificationEvent.record_date)
        .order_by(GamificationEvent.record_date.asc())
    ).all()
    return [(r[0], int(r[1])) for r in rows]


def list_standard_active_dates(db: Session, user_id: uuid.UUID) -> set[date]:
    """Return all dates with >=1 entry on a standard (non-private) tracker."""
    rows = db.scalars(
        select(TrackerDailySummary.record_date)
        .join(Tracker, TrackerDailySummary.tracker_id == Tracker.id)
        .where(
            TrackerDailySummary.user_id == user_id,
            Tracker.user_id == user_id,
            Tracker.visibility == "standard",
            TrackerDailySummary.entry_count > 0,
        )
        .distinct()
    ).all()
    return set(rows)


def list_exempt_dates(db: Session, user_id: uuid.UUID) -> set[date]:
    rows = db.scalars(
        select(DailyRecord.record_date).where(
            DailyRecord.user_id == user_id,
            (DailyRecord.is_rest_day.is_(True)) | (DailyRecord.is_sick_or_travel_day.is_(True)),
        )
    ).all()
    return set(rows)


def list_valid_scores(db: Session, user_id: uuid.UUID) -> list[DailyScore]:
    return list(
        db.scalars(
            select(DailyScore)
            .where(
                DailyScore.user_id == user_id,
                DailyScore.is_current.is_(True),
                DailyScore.is_valid_day.is_(True),
            )
            .order_by(DailyScore.record_date.asc())
        ).all()
    )


def list_reflections(db: Session, user_id: uuid.UUID) -> list[Reflection]:
    return list(
        db.scalars(
            select(Reflection)
            .where(Reflection.user_id == user_id)
            .order_by(Reflection.period_key.asc())
        ).all()
    )
