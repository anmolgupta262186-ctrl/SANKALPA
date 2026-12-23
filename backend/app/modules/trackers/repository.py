"""SQLAlchemy repository for trackers, fields, and entries (strictly user_id scoped)."""

import uuid
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.trackers.models import Tracker, TrackerEntry, TrackerField


def list_trackers(
    db: Session,
    user_id: uuid.UUID,
    *,
    workspace_id: uuid.UUID | None = None,
    include_archived: bool = False,
    include_private: bool = False,
    visibility: str | None = None,
) -> list[Tracker]:
    stmt = select(Tracker).where(Tracker.user_id == user_id)
    if workspace_id is not None:
        stmt = stmt.where(Tracker.workspace_id == workspace_id)
    if not include_archived:
        stmt = stmt.where(Tracker.is_archived.is_(False))
    if visibility in ("standard", "private"):
        stmt = stmt.where(Tracker.visibility == visibility)
    elif not include_private:
        stmt = stmt.where(Tracker.visibility == "standard")
    stmt = stmt.order_by(Tracker.sort_order.asc(), Tracker.created_at_utc.asc())
    return list(db.scalars(stmt).all())


def get_tracker_by_id(
    db: Session,
    user_id: uuid.UUID,
    tracker_id: uuid.UUID,
) -> Tracker | None:
    return db.scalar(
        select(Tracker).where(
            Tracker.user_id == user_id,
            Tracker.id == tracker_id,
        )
    )


def list_fields_for_tracker(
    db: Session,
    user_id: uuid.UUID,
    tracker_id: uuid.UUID,
    *,
    include_archived: bool = True,
) -> list[TrackerField]:
    stmt = select(TrackerField).where(
        TrackerField.user_id == user_id,
        TrackerField.tracker_id == tracker_id,
    )
    if not include_archived:
        stmt = stmt.where(TrackerField.is_archived.is_(False))
    stmt = stmt.order_by(TrackerField.sort_order.asc(), TrackerField.created_at_utc.asc())
    return list(db.scalars(stmt).all())


def get_field_by_id(
    db: Session,
    user_id: uuid.UUID,
    tracker_id: uuid.UUID,
    field_id: uuid.UUID,
) -> TrackerField | None:
    return db.scalar(
        select(TrackerField).where(
            TrackerField.user_id == user_id,
            TrackerField.tracker_id == tracker_id,
            TrackerField.id == field_id,
        )
    )


def count_active_fields(db: Session, user_id: uuid.UUID, tracker_id: uuid.UUID) -> int:
    cnt = db.scalar(
        select(func.count())
        .select_from(TrackerField)
        .where(
            TrackerField.user_id == user_id,
            TrackerField.tracker_id == tracker_id,
            TrackerField.is_archived.is_(False),
        )
    )
    return int(cnt or 0)


def count_entries_for_tracker(db: Session, user_id: uuid.UUID, tracker_id: uuid.UUID) -> int:
    cnt = db.scalar(
        select(func.count())
        .select_from(TrackerEntry)
        .where(
            TrackerEntry.user_id == user_id,
            TrackerEntry.tracker_id == tracker_id,
        )
    )
    return int(cnt or 0)


def count_entries_by_tracker(
    db: Session,
    user_id: uuid.UUID,
    tracker_ids: list[uuid.UUID],
) -> dict[uuid.UUID, int]:
    if not tracker_ids:
        return {}
    rows = db.execute(
        select(TrackerEntry.tracker_id, func.count())
        .where(
            TrackerEntry.user_id == user_id,
            TrackerEntry.tracker_id.in_(tracker_ids),
        )
        .group_by(TrackerEntry.tracker_id)
    ).all()
    return {tid: int(cnt) for tid, cnt in rows}


def has_multi_entry_date(db: Session, user_id: uuid.UUID, tracker_id: uuid.UUID) -> bool:
    cnt = db.scalar(
        select(func.count())
        .select_from(TrackerEntry)
        .where(
            TrackerEntry.user_id == user_id,
            TrackerEntry.tracker_id == tracker_id,
        )
        .group_by(TrackerEntry.record_date)
        .having(func.count() > 1)
        .limit(1)
    )
    return cnt is not None


def get_entry_by_id(
    db: Session,
    user_id: uuid.UUID,
    entry_id: uuid.UUID,
) -> TrackerEntry | None:
    return db.scalar(
        select(TrackerEntry).where(
            TrackerEntry.user_id == user_id,
            TrackerEntry.id == entry_id,
        )
    )


def get_entry_by_client_id(
    db: Session,
    user_id: uuid.UUID,
    client_entry_id: str,
) -> TrackerEntry | None:
    return db.scalar(
        select(TrackerEntry).where(
            TrackerEntry.user_id == user_id,
            TrackerEntry.client_entry_id == client_entry_id,
        )
    )


def get_single_daily_entry(
    db: Session,
    user_id: uuid.UUID,
    tracker_id: uuid.UUID,
    record_date: date,
) -> TrackerEntry | None:
    return db.scalar(
        select(TrackerEntry)
        .where(
            TrackerEntry.user_id == user_id,
            TrackerEntry.tracker_id == tracker_id,
            TrackerEntry.record_date == record_date,
        )
        .order_by(TrackerEntry.created_at_utc.asc())
        .limit(1)
    )


def list_entries(
    db: Session,
    user_id: uuid.UUID,
    tracker_id: uuid.UUID,
    *,
    from_date: date | None = None,
    to_date: date | None = None,
    limit: int = 100,
    offset: int = 0,
) -> list[TrackerEntry]:
    stmt = select(TrackerEntry).where(
        TrackerEntry.user_id == user_id,
        TrackerEntry.tracker_id == tracker_id,
    )
    if from_date is not None:
        stmt = stmt.where(TrackerEntry.record_date >= from_date)
    if to_date is not None:
        stmt = stmt.where(TrackerEntry.record_date <= to_date)
    stmt = (
        stmt.order_by(
            TrackerEntry.record_date.desc(),
            TrackerEntry.occurred_at_utc.desc(),
            TrackerEntry.created_at_utc.desc(),
        )
        .offset(offset)
        .limit(limit)
    )
    return list(db.scalars(stmt).all())


def list_entries_in_range_asc(
    db: Session,
    user_id: uuid.UUID,
    tracker_id: uuid.UUID,
    from_date: date,
    to_date: date,
) -> list[TrackerEntry]:
    stmt = (
        select(TrackerEntry)
        .where(
            TrackerEntry.user_id == user_id,
            TrackerEntry.tracker_id == tracker_id,
            TrackerEntry.record_date >= from_date,
            TrackerEntry.record_date <= to_date,
        )
        .order_by(
            TrackerEntry.record_date.asc(),
            TrackerEntry.occurred_at_utc.asc(),
            TrackerEntry.created_at_utc.asc(),
        )
    )
    return list(db.scalars(stmt).all())
