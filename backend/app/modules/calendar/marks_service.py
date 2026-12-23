"""Manual overall (zero-tracker) and per-tracker calendar date marks (ARD-10, ARD-11)."""

import uuid
from datetime import date

from fastapi import status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.timezones import utc_now
from app.modules.calendar import presets_service, repository, summary_service
from app.modules.calendar.models import CalendarDayMark
from app.modules.calendar.schemas import DayMarkRead, DayMarkUpsert
from app.modules.trackers.models import Tracker


def _to_read(row: CalendarDayMark) -> DayMarkRead:
    return DayMarkRead(
        id=row.id,
        user_id=row.user_id,
        record_date=row.record_date,
        scope_type=row.scope_type,  # type: ignore[arg-type]
        tracker_id=row.tracker_id,
        preset_id=row.preset_id,
        status_key=row.status_key,
        status_kind=row.status_kind,  # type: ignore[arg-type]
        status_label_snapshot=row.status_label_snapshot,
        color_token_snapshot=row.color_token_snapshot,
        notes=row.notes,
        created_at_utc=row.created_at_utc,
        updated_at_utc=row.updated_at_utc,
        version=row.version,
    )


def _resolve_mark_style(
    db: Session,
    user_id: uuid.UUID,
    payload: DayMarkUpsert,
) -> tuple[uuid.UUID | None, str, str, str, str]:
    presets_service.ensure_default_presets(db, user_id)
    if payload.preset_id is not None:
        preset = repository.get_preset_by_id(db, user_id, payload.preset_id)
        if preset is None:
            raise AppError(
                status_code=status.HTTP_404_NOT_FOUND,
                code="PRESET_NOT_FOUND",
                message="Status preset not found.",
            )
        return (
            preset.id,
            preset.status_key,
            preset.status_kind,
            preset.label,
            preset.color_token,
        )

    if payload.status_key is not None:
        preset = repository.get_preset_by_key(db, user_id, payload.status_key)
        if preset is not None:
            return (
                preset.id,
                preset.status_key,
                preset.status_kind,
                preset.label,
                preset.color_token,
            )

    if (
        not payload.status_key
        or not payload.status_kind
        or not payload.status_label
        or not payload.color_token
    ):
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message=(
                "Provide either preset_id (or known status_key), or full custom "
                "status_key/status_kind/status_label/color_token."
            ),
        )
    return (
        None,
        payload.status_key,
        payload.status_kind,
        payload.status_label,
        payload.color_token,
    )


def list_marks(
    db: Session,
    user_id: uuid.UUID,
    *,
    scope: str | None = None,
    tracker_id: uuid.UUID | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
) -> list[DayMarkRead]:
    if scope is not None and scope not in ("overall", "tracker"):
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message="scope must be 'overall' or 'tracker'.",
        )
    if tracker_id is not None:
        tracker = db.scalar(
            select(Tracker).where(Tracker.user_id == user_id, Tracker.id == tracker_id)
        )
        if tracker is None:
            raise AppError(
                status_code=status.HTTP_404_NOT_FOUND,
                code="TRACKER_NOT_FOUND",
                message="Tracker not found.",
            )
    rows = repository.list_marks_in_range(
        db,
        user_id,
        scope_type=scope,
        tracker_id=tracker_id,
        from_date=from_date,
        to_date=to_date,
        exclude_private=(tracker_id is None),
    )
    return [_to_read(r) for r in rows]


def upsert_overall_mark(
    db: Session,
    user_id: uuid.UUID,
    record_date: date,
    payload: DayMarkUpsert,
) -> DayMarkRead:
    preset_id, s_key, s_kind, s_label, s_color = _resolve_mark_style(db, user_id, payload)
    existing = repository.get_overall_mark(db, user_id, record_date)
    now = utc_now()
    if existing is None:
        row = CalendarDayMark(
            id=uuid.uuid4(),
            user_id=user_id,
            record_date=record_date,
            scope_type="overall",
            tracker_id=None,
            preset_id=preset_id,
            status_key=s_key,
            status_kind=s_kind,
            status_label_snapshot=s_label,
            color_token_snapshot=s_color,
            notes=payload.notes,
            created_at_utc=now,
            updated_at_utc=now,
            version=1,
        )
        db.add(row)
    else:
        if payload.version is not None and existing.version != payload.version:
            raise AppError(
                status_code=status.HTTP_409_CONFLICT,
                code="VERSION_CONFLICT",
                message="Calendar mark was updated elsewhere. Reload and try again.",
                details={"expected_version": payload.version, "actual_version": existing.version},
            )
        existing.preset_id = preset_id
        existing.status_key = s_key
        existing.status_kind = s_kind
        existing.status_label_snapshot = s_label
        existing.color_token_snapshot = s_color
        if "notes" in payload.model_fields_set:
            existing.notes = payload.notes
        existing.version += 1
        existing.updated_at_utc = now
        row = existing
    db.commit()
    db.refresh(row)
    return _to_read(row)


def delete_overall_mark(
    db: Session,
    user_id: uuid.UUID,
    record_date: date,
) -> None:
    existing = repository.get_overall_mark(db, user_id, record_date)
    if existing is not None:
        db.delete(existing)
        db.commit()


def upsert_tracker_mark(
    db: Session,
    user_id: uuid.UUID,
    tracker_id: uuid.UUID,
    record_date: date,
    payload: DayMarkUpsert,
) -> DayMarkRead:
    tracker = db.scalar(select(Tracker).where(Tracker.user_id == user_id, Tracker.id == tracker_id))
    if tracker is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="TRACKER_NOT_FOUND",
            message="Tracker not found.",
        )
    preset_id, s_key, s_kind, s_label, s_color = _resolve_mark_style(db, user_id, payload)
    existing = repository.get_tracker_mark(db, user_id, tracker_id, record_date)
    now = utc_now()
    if existing is None:
        row = CalendarDayMark(
            id=uuid.uuid4(),
            user_id=user_id,
            record_date=record_date,
            scope_type="tracker",
            tracker_id=tracker_id,
            preset_id=preset_id,
            status_key=s_key,
            status_kind=s_kind,
            status_label_snapshot=s_label,
            color_token_snapshot=s_color,
            notes=payload.notes,
            created_at_utc=now,
            updated_at_utc=now,
            version=1,
        )
        db.add(row)
    else:
        if payload.version is not None and existing.version != payload.version:
            raise AppError(
                status_code=status.HTTP_409_CONFLICT,
                code="VERSION_CONFLICT",
                message="Tracker mark was updated elsewhere. Reload and try again.",
                details={"expected_version": payload.version, "actual_version": existing.version},
            )
        existing.preset_id = preset_id
        existing.status_key = s_key
        existing.status_kind = s_kind
        existing.status_label_snapshot = s_label
        existing.color_token_snapshot = s_color
        if "notes" in payload.model_fields_set:
            existing.notes = payload.notes
        existing.version += 1
        existing.updated_at_utc = now
        row = existing
    db.flush()
    summary_service.recompute_daily_summary(db, user_id, tracker_id, record_date, commit=False)
    db.commit()
    db.refresh(row)
    return _to_read(row)


def delete_tracker_mark(
    db: Session,
    user_id: uuid.UUID,
    tracker_id: uuid.UUID,
    record_date: date,
) -> None:
    tracker = db.scalar(select(Tracker).where(Tracker.user_id == user_id, Tracker.id == tracker_id))
    if tracker is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="TRACKER_NOT_FOUND",
            message="Tracker not found.",
        )
    existing = repository.get_tracker_mark(db, user_id, tracker_id, record_date)
    if existing is not None:
        db.delete(existing)
        db.flush()
        summary_service.recompute_daily_summary(db, user_id, tracker_id, record_date, commit=False)
        db.commit()
