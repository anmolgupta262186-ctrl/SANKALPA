"""SQLAlchemy repository for calendar presets, manual marks, day records, and summaries."""

import uuid
from datetime import date

from sqlalchemy import and_, delete, func, select
from sqlalchemy.orm import Session

from app.models.daily_record import DailyRecord
from app.modules.calendar.models import (
    CalendarDayMark,
    CalendarStatusPreset,
    TrackerDailySummary,
)
from app.modules.trackers.models import Tracker, TrackerEntry, TrackerField


def list_presets(
    db: Session,
    user_id: uuid.UUID,
    *,
    include_archived: bool = False,
) -> list[CalendarStatusPreset]:
    stmt = select(CalendarStatusPreset).where(CalendarStatusPreset.user_id == user_id)
    if not include_archived:
        stmt = stmt.where(CalendarStatusPreset.is_archived.is_(False))
    stmt = stmt.order_by(
        CalendarStatusPreset.sort_order.asc(),
        CalendarStatusPreset.created_at_utc.asc(),
    )
    return list(db.scalars(stmt).all())


def count_all_presets(db: Session, user_id: uuid.UUID) -> int:
    cnt = db.scalar(
        select(func.count())
        .select_from(CalendarStatusPreset)
        .where(CalendarStatusPreset.user_id == user_id)
    )
    return int(cnt or 0)


def count_active_presets(db: Session, user_id: uuid.UUID) -> int:
    cnt = db.scalar(
        select(func.count())
        .select_from(CalendarStatusPreset)
        .where(
            CalendarStatusPreset.user_id == user_id,
            CalendarStatusPreset.is_archived.is_(False),
        )
    )
    return int(cnt or 0)


def get_preset_by_id(
    db: Session,
    user_id: uuid.UUID,
    preset_id: uuid.UUID,
) -> CalendarStatusPreset | None:
    return db.scalar(
        select(CalendarStatusPreset).where(
            CalendarStatusPreset.user_id == user_id,
            CalendarStatusPreset.id == preset_id,
        )
    )


def get_preset_by_key(
    db: Session,
    user_id: uuid.UUID,
    status_key: str,
) -> CalendarStatusPreset | None:
    return db.scalar(
        select(CalendarStatusPreset).where(
            CalendarStatusPreset.user_id == user_id,
            CalendarStatusPreset.status_key == status_key,
        )
    )


def get_overall_mark(
    db: Session,
    user_id: uuid.UUID,
    record_date: date,
) -> CalendarDayMark | None:
    return db.scalar(
        select(CalendarDayMark).where(
            CalendarDayMark.user_id == user_id,
            CalendarDayMark.scope_type == "overall",
            CalendarDayMark.record_date == record_date,
        )
    )


def get_tracker_mark(
    db: Session,
    user_id: uuid.UUID,
    tracker_id: uuid.UUID,
    record_date: date,
) -> CalendarDayMark | None:
    return db.scalar(
        select(CalendarDayMark).where(
            CalendarDayMark.user_id == user_id,
            CalendarDayMark.scope_type == "tracker",
            CalendarDayMark.tracker_id == tracker_id,
            CalendarDayMark.record_date == record_date,
        )
    )


def list_marks_in_range(
    db: Session,
    user_id: uuid.UUID,
    *,
    scope_type: str | None = None,
    tracker_id: uuid.UUID | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
    exclude_private: bool = True,
) -> list[CalendarDayMark]:
    stmt = select(CalendarDayMark).where(CalendarDayMark.user_id == user_id)
    if scope_type is not None:
        stmt = stmt.where(CalendarDayMark.scope_type == scope_type)
    if tracker_id is not None:
        stmt = stmt.where(CalendarDayMark.tracker_id == tracker_id)
    elif exclude_private:
        private_sub = select(Tracker.id).where(
            Tracker.user_id == user_id,
            Tracker.visibility == "private",
        )
        stmt = stmt.where(
            (CalendarDayMark.scope_type == "overall")
            | (~CalendarDayMark.tracker_id.in_(private_sub))
        )
    if from_date is not None:
        stmt = stmt.where(CalendarDayMark.record_date >= from_date)
    if to_date is not None:
        stmt = stmt.where(CalendarDayMark.record_date <= to_date)
    stmt = stmt.order_by(CalendarDayMark.record_date.asc(), CalendarDayMark.created_at_utc.asc())
    return list(db.scalars(stmt).all())


def get_daily_record(
    db: Session,
    user_id: uuid.UUID,
    record_date: date,
) -> DailyRecord | None:
    return db.scalar(
        select(DailyRecord).where(
            DailyRecord.user_id == user_id,
            DailyRecord.record_date == record_date,
        )
    )


def list_daily_records_in_range(
    db: Session,
    user_id: uuid.UUID,
    from_date: date,
    to_date: date,
) -> list[DailyRecord]:
    return list(
        db.scalars(
            select(DailyRecord).where(
                DailyRecord.user_id == user_id,
                DailyRecord.record_date >= from_date,
                DailyRecord.record_date <= to_date,
            )
        ).all()
    )


def get_summary(
    db: Session,
    user_id: uuid.UUID,
    tracker_id: uuid.UUID,
    record_date: date,
) -> TrackerDailySummary | None:
    return db.scalar(
        select(TrackerDailySummary).where(
            TrackerDailySummary.user_id == user_id,
            TrackerDailySummary.tracker_id == tracker_id,
            TrackerDailySummary.record_date == record_date,
        )
    )


def list_summaries_for_date(
    db: Session,
    user_id: uuid.UUID,
    record_date: date,
    *,
    exclude_private: bool = True,
) -> list[tuple[TrackerDailySummary, Tracker]]:
    stmt = (
        select(TrackerDailySummary, Tracker)
        .join(
            Tracker,
            and_(
                Tracker.id == TrackerDailySummary.tracker_id,
                Tracker.user_id == user_id,
            ),
        )
        .where(
            TrackerDailySummary.user_id == user_id,
            TrackerDailySummary.record_date == record_date,
        )
    )
    if exclude_private:
        stmt = stmt.where(Tracker.visibility == "standard")
    stmt = stmt.order_by(Tracker.sort_order.asc(), Tracker.name.asc())
    return [(row[0], row[1]) for row in db.execute(stmt).all()]


def list_summaries_in_range(
    db: Session,
    user_id: uuid.UUID,
    from_date: date,
    to_date: date,
    *,
    tracker_id: uuid.UUID | None = None,
    exclude_private: bool = True,
) -> list[TrackerDailySummary]:
    stmt = select(TrackerDailySummary).where(
        TrackerDailySummary.user_id == user_id,
        TrackerDailySummary.record_date >= from_date,
        TrackerDailySummary.record_date <= to_date,
    )
    if tracker_id is not None:
        stmt = stmt.where(TrackerDailySummary.tracker_id == tracker_id)
    elif exclude_private:
        std_sub = select(Tracker.id).where(
            Tracker.user_id == user_id,
            Tracker.visibility == "standard",
            Tracker.show_in_calendar.is_(True),
            Tracker.is_archived.is_(False),
        )
        stmt = stmt.where(TrackerDailySummary.tracker_id.in_(std_sub))
    return list(db.scalars(stmt).all())


def delete_summaries_in_range(
    db: Session,
    user_id: uuid.UUID,
    from_date: date,
    to_date: date,
    *,
    tracker_id: uuid.UUID | None = None,
) -> None:
    stmt = delete(TrackerDailySummary).where(
        TrackerDailySummary.user_id == user_id,
        TrackerDailySummary.record_date >= from_date,
        TrackerDailySummary.record_date <= to_date,
    )
    if tracker_id is not None:
        stmt = stmt.where(TrackerDailySummary.tracker_id == tracker_id)
    db.execute(stmt)


def list_entries_for_rebuild(
    db: Session,
    user_id: uuid.UUID,
    from_date: date,
    to_date: date,
    *,
    tracker_id: uuid.UUID | None = None,
) -> list[TrackerEntry]:
    stmt = select(TrackerEntry).where(
        TrackerEntry.user_id == user_id,
        TrackerEntry.record_date >= from_date,
        TrackerEntry.record_date <= to_date,
    )
    if tracker_id is not None:
        stmt = stmt.where(TrackerEntry.tracker_id == tracker_id)
    stmt = stmt.order_by(
        TrackerEntry.tracker_id.asc(),
        TrackerEntry.record_date.asc(),
        TrackerEntry.occurred_at_utc.asc(),
        TrackerEntry.created_at_utc.asc(),
    )
    return list(db.scalars(stmt).all())


def list_fields_for_trackers(
    db: Session,
    user_id: uuid.UUID,
    tracker_ids: list[uuid.UUID],
) -> list[TrackerField]:
    if not tracker_ids:
        return []
    return list(
        db.scalars(
            select(TrackerField)
            .where(
                TrackerField.user_id == user_id,
                TrackerField.tracker_id.in_(tracker_ids),
            )
            .order_by(TrackerField.sort_order.asc())
        ).all()
    )


def list_entries_for_date(
    db: Session,
    user_id: uuid.UUID,
    record_date: date,
    tracker_ids: list[uuid.UUID],
) -> list[TrackerEntry]:
    if not tracker_ids:
        return []
    return list(
        db.scalars(
            select(TrackerEntry)
            .where(
                TrackerEntry.user_id == user_id,
                TrackerEntry.record_date == record_date,
                TrackerEntry.tracker_id.in_(tracker_ids),
            )
            .order_by(TrackerEntry.occurred_at_utc.asc(), TrackerEntry.created_at_utc.asc())
        ).all()
    )


def list_summaries_for_trackers_in_range(
    db: Session,
    user_id: uuid.UUID,
    tracker_ids: list[uuid.UUID],
    from_date: date,
    to_date: date,
) -> list[TrackerDailySummary]:
    if not tracker_ids:
        return []
    return list(
        db.scalars(
            select(TrackerDailySummary).where(
                TrackerDailySummary.user_id == user_id,
                TrackerDailySummary.tracker_id.in_(tracker_ids),
                TrackerDailySummary.record_date >= from_date,
                TrackerDailySummary.record_date <= to_date,
            )
        ).all()
    )


def get_activity_year_bounds(
    db: Session,
    user_id: uuid.UUID,
    *,
    tracker_id: uuid.UUID | None = None,
    exclude_private: bool = True,
) -> tuple[int | None, int | None]:
    """Return (min_year, max_year) across summaries and marks strictly scoped by user_id."""
    dates: list[date] = []

    sum_stmt = select(
        func.min(TrackerDailySummary.record_date),
        func.max(TrackerDailySummary.record_date),
    ).where(TrackerDailySummary.user_id == user_id)
    if tracker_id is not None:
        sum_stmt = sum_stmt.where(TrackerDailySummary.tracker_id == tracker_id)
    elif exclude_private:
        std_sub = select(Tracker.id).where(
            Tracker.user_id == user_id,
            Tracker.visibility == "standard",
        )
        sum_stmt = sum_stmt.where(TrackerDailySummary.tracker_id.in_(std_sub))
    s_min, s_max = db.execute(sum_stmt).one()
    if s_min is not None:
        dates.append(s_min)
    if s_max is not None:
        dates.append(s_max)

    mark_stmt = select(
        func.min(CalendarDayMark.record_date),
        func.max(CalendarDayMark.record_date),
    ).where(CalendarDayMark.user_id == user_id)
    if tracker_id is not None:
        mark_stmt = mark_stmt.where(
            CalendarDayMark.scope_type == "tracker",
            CalendarDayMark.tracker_id == tracker_id,
        )
    else:
        mark_stmt = mark_stmt.where(CalendarDayMark.scope_type == "overall")
    m_min, m_max = db.execute(mark_stmt).one()
    if m_min is not None:
        dates.append(m_min)
    if m_max is not None:
        dates.append(m_max)

    if not dates:
        return None, None
    return min(d.year for d in dates), max(d.year for d in dates)
