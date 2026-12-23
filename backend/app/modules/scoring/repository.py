"""SQLAlchemy repository for scoring formula versions, daily_scores, and snapshots."""

import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.scoring.models import (
    DailyScore,
    ScoringFormulaVersion,
    TrackerScoreSnapshot,
)


def list_formula_versions(db: Session) -> list[ScoringFormulaVersion]:
    return list(
        db.scalars(
            select(ScoringFormulaVersion).order_by(ScoringFormulaVersion.released_at_utc.asc())
        ).all()
    )


def get_formula_version(db: Session, version: str) -> ScoringFormulaVersion | None:
    return db.get(ScoringFormulaVersion, version)


def get_current_daily_score(
    db: Session, user_id: uuid.UUID, record_date: date
) -> DailyScore | None:
    return db.scalar(
        select(DailyScore).where(
            DailyScore.user_id == user_id,
            DailyScore.record_date == record_date,
            DailyScore.is_current.is_(True),
        )
    )


def list_daily_score_history(
    db: Session, user_id: uuid.UUID, record_date: date
) -> list[DailyScore]:
    return list(
        db.scalars(
            select(DailyScore)
            .where(DailyScore.user_id == user_id, DailyScore.record_date == record_date)
            .order_by(DailyScore.is_current.desc(), DailyScore.computed_at_utc.desc())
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


def list_trailing_valid_scores(
    db: Session,
    user_id: uuid.UUID,
    from_date: date,
    to_date: date,
) -> list[Decimal]:
    rows = db.scalars(
        select(DailyScore.total_score).where(
            DailyScore.user_id == user_id,
            DailyScore.is_current.is_(True),
            DailyScore.is_valid_day.is_(True),
            DailyScore.total_score.is_not(None),
            DailyScore.record_date >= from_date,
            DailyScore.record_date <= to_date,
        )
    ).all()
    return [r for r in rows if r is not None]


def list_snapshots_for_daily_score(
    db: Session, user_id: uuid.UUID, daily_score_id: uuid.UUID
) -> list[TrackerScoreSnapshot]:
    return list(
        db.scalars(
            select(TrackerScoreSnapshot)
            .where(
                TrackerScoreSnapshot.user_id == user_id,
                TrackerScoreSnapshot.daily_score_id == daily_score_id,
            )
            .order_by(
                TrackerScoreSnapshot.weight_snapshot.desc(),
                TrackerScoreSnapshot.tracker_name_snapshot.asc(),
            )
        ).all()
    )
