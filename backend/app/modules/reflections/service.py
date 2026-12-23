"""Domain service for Core System reflections (ARD-04, ARD-11)."""

import re
import uuid
from datetime import date

from fastapi import status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.timezones import utc_now
from app.modules.reflections import repository
from app.modules.reflections.models import Reflection
from app.modules.reflections.schemas import (
    MissedTargetItem,
    PeriodType,
    ReflectionLookupRead,
    ReflectionRead,
    ReflectionSummaryRead,
    ReflectionUpsert,
)
from app.modules.trackers.models import Tracker

_DAILY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_WEEKLY_RE = re.compile(r"^(\d{4})-W(\d{2})$")
_MONTHLY_RE = re.compile(r"^(\d{4})-(\d{2})$")


def validate_period_key(period_type: str, period_key: str) -> None:
    if period_type == "daily":
        if not _DAILY_RE.match(period_key):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="INVALID_PERIOD_KEY",
                message="Daily period_key must use YYYY-MM-DD format.",
            )
        try:
            date.fromisoformat(period_key)
        except ValueError as exc:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="INVALID_PERIOD_KEY",
                message=f"Invalid calendar date '{period_key}'.",
            ) from exc
    elif period_type == "weekly":
        m = _WEEKLY_RE.match(period_key)
        if not m:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="INVALID_PERIOD_KEY",
                message="Weekly period_key must use ISO YYYY-Www format (e.g. 2026-W52).",
            )
        year, week = int(m.group(1)), int(m.group(2))
        try:
            date.fromisocalendar(year, week, 1)
        except ValueError as exc:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="INVALID_PERIOD_KEY",
                message=f"Invalid ISO week '{period_key}'.",
            ) from exc
    elif period_type == "monthly":
        m = _MONTHLY_RE.match(period_key)
        if not m:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="INVALID_PERIOD_KEY",
                message="Monthly period_key must use YYYY-MM format.",
            )
        month = int(m.group(2))
        if not (1 <= month <= 12):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="INVALID_PERIOD_KEY",
                message=f"Invalid month in '{period_key}'.",
            )
    else:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="INVALID_PERIOD_TYPE",
            message="period_type must be 'daily', 'weekly', or 'monthly'.",
        )


def _to_read(row: Reflection) -> ReflectionRead:
    missed: list[MissedTargetItem] | None = None
    if row.missed_targets_json is not None:
        missed = [MissedTargetItem.model_validate(item) for item in row.missed_targets_json]
    return ReflectionRead(
        id=row.id,
        user_id=row.user_id,
        period_type=row.period_type,  # type: ignore[arg-type]
        period_key=row.period_key,
        mood_rating=row.mood_rating,
        energy_rating=row.energy_rating,
        wins_text=row.wins_text,
        friction_text=row.friction_text,
        next_focus_text=row.next_focus_text,
        missed_targets_json=missed,
        freeform_markdown=row.freeform_markdown,
        honesty_check_completed=row.honesty_check_completed,
        created_at_utc=row.created_at_utc,
        updated_at_utc=row.updated_at_utc,
        version=row.version,
    )


def _validate_missed_targets(
    db: Session,
    user_id: uuid.UUID,
    items: list[MissedTargetItem] | None,
) -> list[dict[str, object]] | None:
    if items is None:
        return None
    out: list[dict[str, object]] = []
    for item in items:
        label = item.tracker_label
        if item.tracker_id is not None:
            tracker = db.scalar(
                select(Tracker).where(
                    Tracker.user_id == user_id,
                    Tracker.id == item.tracker_id,
                )
            )
            if tracker is None:
                raise AppError(
                    status_code=status.HTTP_404_NOT_FOUND,
                    code="TRACKER_NOT_FOUND",
                    message="Referenced tracker in missed_targets_json not found.",
                )
            if tracker.visibility == "private":
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="PRIVATE_TRACKER_DISALLOWED_IN_REFLECTION",
                    message="Private trackers cannot be linked in Core reflections.",
                )
            if not label:
                label = tracker.name
        out.append(
            {
                "tracker_id": str(item.tracker_id) if item.tracker_id is not None else None,
                "tracker_label": label,
                "reason_code": item.reason_code.strip(),
                "note": item.note,
            }
        )
    return out


def get_reflection_lookup(
    db: Session,
    user_id: uuid.UUID,
    period_type: PeriodType,
    period_key: str,
) -> ReflectionLookupRead:
    validate_period_key(period_type, period_key)
    row = repository.get_by_period(db, user_id, period_type, period_key)
    return ReflectionLookupRead(
        exists=row is not None,
        period_type=period_type,
        period_key=period_key,
        reflection=_to_read(row) if row is not None else None,
    )


def get_daily_summary_for_dashboard(
    db: Session,
    user_id: uuid.UUID,
    record_date: date,
) -> ReflectionSummaryRead:
    key = record_date.isoformat()
    row = repository.get_by_period(db, user_id, "daily", key)
    if row is None:
        return ReflectionSummaryRead(period_key=key, exists=False)
    return ReflectionSummaryRead(
        period_key=key,
        exists=True,
        mood_rating=row.mood_rating,
        energy_rating=row.energy_rating,
        honesty_check_completed=row.honesty_check_completed,
        has_wins=bool(row.wins_text and row.wins_text.strip()),
        has_friction=bool(row.friction_text and row.friction_text.strip()),
        updated_at_utc=row.updated_at_utc,
    )


def upsert_reflection(
    db: Session,
    user_id: uuid.UUID,
    period_type: PeriodType,
    period_key: str,
    payload: ReflectionUpsert,
) -> ReflectionRead:
    validate_period_key(period_type, period_key)
    missed = _validate_missed_targets(db, user_id, payload.missed_targets_json)
    existing = repository.get_by_period(db, user_id, period_type, period_key)
    now = utc_now()

    if existing is not None:
        if payload.version is not None and existing.version != payload.version:
            raise AppError(
                status_code=status.HTTP_409_CONFLICT,
                code="VERSION_CONFLICT",
                message="Reflection was updated elsewhere. Reload and try again.",
                details={
                    "expected_version": payload.version,
                    "actual_version": existing.version,
                },
            )
        existing.mood_rating = payload.mood_rating
        existing.energy_rating = payload.energy_rating
        existing.wins_text = payload.wins_text
        existing.friction_text = payload.friction_text
        existing.next_focus_text = payload.next_focus_text
        existing.missed_targets_json = missed
        existing.freeform_markdown = payload.freeform_markdown
        existing.honesty_check_completed = payload.honesty_check_completed
        existing.version += 1
        existing.updated_at_utc = now
        row = existing
    else:
        row = Reflection(
            id=uuid.uuid4(),
            user_id=user_id,
            period_type=period_type,
            period_key=period_key,
            mood_rating=payload.mood_rating,
            energy_rating=payload.energy_rating,
            wins_text=payload.wins_text,
            friction_text=payload.friction_text,
            next_focus_text=payload.next_focus_text,
            missed_targets_json=missed,
            freeform_markdown=payload.freeform_markdown,
            honesty_check_completed=payload.honesty_check_completed,
            created_at_utc=now,
            updated_at_utc=now,
            version=1,
        )
        db.add(row)

    db.flush()
    from app.modules.gamification import service as gamification_service

    gamification_service.on_reflection_saved(db, user_id, period_type, period_key, row)
    db.commit()
    db.refresh(row)
    return _to_read(row)


def delete_reflection(
    db: Session,
    user_id: uuid.UUID,
    period_type: PeriodType,
    period_key: str,
) -> None:
    validate_period_key(period_type, period_key)
    row = repository.get_by_period(db, user_id, period_type, period_key)
    if row is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="REFLECTION_NOT_FOUND",
            message="Reflection not found.",
        )
    db.delete(row)
    db.commit()


def list_reflections(
    db: Session,
    user_id: uuid.UUID,
    *,
    period_type: PeriodType | None = None,
    from_key: str | None = None,
    to_key: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[ReflectionRead]:
    rows = repository.list_reflections(
        db,
        user_id,
        period_type=period_type,
        from_key=from_key,
        to_key=to_key,
        limit=limit,
        offset=offset,
    )
    return [_to_read(r) for r in rows]


def search_reflections(
    db: Session,
    user_id: uuid.UUID,
    query: str,
    *,
    period_type: PeriodType | None = None,
    limit: int = 30,
) -> list[ReflectionRead]:
    cleaned = query.strip()
    if not cleaned:
        return list_reflections(db, user_id, period_type=period_type, limit=limit)
    rows = repository.search_reflections(
        db,
        user_id,
        cleaned,
        period_type=period_type,
        limit=limit,
    )
    return [_to_read(r) for r in rows]
