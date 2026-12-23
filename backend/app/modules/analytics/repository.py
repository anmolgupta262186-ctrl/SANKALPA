"""Batched read-only repository queries for Analytics (strict user_id & private isolation)."""

import uuid
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.daily_record import DailyRecord
from app.modules.calendar.models import TrackerDailySummary
from app.modules.reflections.models import Reflection
from app.modules.scoring.models import DailyScore, TrackerScoreSnapshot
from app.modules.trackers.models import Tracker, TrackerField
from app.modules.workspaces.models import TrackerCategory, Workspace


def list_standard_trackers(
    db: Session,
    user_id: uuid.UUID,
    *,
    include_archived: bool = False,
) -> list[Tracker]:
    stmt = select(Tracker).where(
        Tracker.user_id == user_id,
        Tracker.visibility == "standard",
    )
    if not include_archived:
        stmt = stmt.where(Tracker.is_archived.is_(False))
    return list(db.scalars(stmt.order_by(Tracker.sort_order.asc(), Tracker.name.asc())).all())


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


def list_private_tracker_ids(db: Session, user_id: uuid.UUID) -> set[uuid.UUID]:
    return set(
        db.scalars(
            select(Tracker.id).where(
                Tracker.user_id == user_id,
                Tracker.visibility == "private",
            )
        ).all()
    )


def list_primary_fields(
    db: Session,
    user_id: uuid.UUID,
    tracker_ids: list[uuid.UUID],
) -> dict[uuid.UUID, TrackerField]:
    if not tracker_ids:
        return {}
    rows = db.scalars(
        select(TrackerField).where(
            TrackerField.user_id == user_id,
            TrackerField.tracker_id.in_(tracker_ids),
            TrackerField.is_primary_metric.is_(True),
            TrackerField.is_archived.is_(False),
        )
    ).all()
    return {r.tracker_id: r for r in rows}


def list_workspaces(
    db: Session,
    user_id: uuid.UUID,
    *,
    include_archived: bool = False,
) -> list[Workspace]:
    stmt = select(Workspace).where(Workspace.user_id == user_id)
    if not include_archived:
        stmt = stmt.where(Workspace.is_archived.is_(False))
    return list(db.scalars(stmt.order_by(Workspace.sort_order.asc(), Workspace.name.asc())).all())


def list_categories(
    db: Session,
    user_id: uuid.UUID,
    *,
    include_archived: bool = False,
) -> list[TrackerCategory]:
    stmt = select(TrackerCategory).where(TrackerCategory.user_id == user_id)
    if not include_archived:
        stmt = stmt.where(TrackerCategory.is_archived.is_(False))
    return list(
        db.scalars(
            stmt.order_by(TrackerCategory.sort_order.asc(), TrackerCategory.name.asc())
        ).all()
    )


def list_summaries_in_range(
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
            select(TrackerDailySummary)
            .where(
                TrackerDailySummary.user_id == user_id,
                TrackerDailySummary.tracker_id.in_(tracker_ids),
                TrackerDailySummary.record_date >= from_date,
                TrackerDailySummary.record_date <= to_date,
            )
            .order_by(TrackerDailySummary.record_date.asc())
        ).all()
    )


def list_daily_records_in_range(
    db: Session,
    user_id: uuid.UUID,
    from_date: date,
    to_date: date,
) -> list[DailyRecord]:
    return list(
        db.scalars(
            select(DailyRecord)
            .where(
                DailyRecord.user_id == user_id,
                DailyRecord.record_date >= from_date,
                DailyRecord.record_date <= to_date,
            )
            .order_by(DailyRecord.record_date.asc())
        ).all()
    )


def list_current_scores_in_range(
    db: Session,
    user_id: uuid.UUID,
    from_date: date,
    to_date: date,
) -> list[DailyScore]:
    return list(
        db.scalars(
            select(DailyScore)
            .where(
                DailyScore.user_id == user_id,
                DailyScore.is_current.is_(True),
                DailyScore.record_date >= from_date,
                DailyScore.record_date <= to_date,
            )
            .order_by(DailyScore.record_date.asc())
        ).all()
    )


def list_standard_score_snapshots(
    db: Session,
    user_id: uuid.UUID,
    daily_score_ids: list[uuid.UUID],
    private_tracker_ids: set[uuid.UUID],
) -> list[TrackerScoreSnapshot]:
    """Load score snapshots excluding any private tracker snapshot (historic or live)."""
    if not daily_score_ids:
        return []
    rows = db.scalars(
        select(TrackerScoreSnapshot).where(
            TrackerScoreSnapshot.user_id == user_id,
            TrackerScoreSnapshot.daily_score_id.in_(daily_score_ids),
        )
    ).all()
    out: list[TrackerScoreSnapshot] = []
    for s in rows:
        if s.tracker_id is not None and s.tracker_id in private_tracker_ids:
            continue
        if bool((s.inputs_snapshot_json or {}).get("is_private", False)):
            continue
        out.append(s)
    return out


def list_reflections_in_range(
    db: Session,
    user_id: uuid.UUID,
    *,
    period_type: str,
    from_key: str,
    to_key: str,
) -> list[Reflection]:
    return list(
        db.scalars(
            select(Reflection)
            .where(
                Reflection.user_id == user_id,
                Reflection.period_type == period_type,
                Reflection.period_key >= from_key,
                Reflection.period_key <= to_key,
            )
            .order_by(Reflection.period_key.asc())
        ).all()
    )
