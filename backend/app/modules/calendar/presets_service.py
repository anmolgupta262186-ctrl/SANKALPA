"""Calendar status presets service with lazy seeding of 4 defaults (ARD-10)."""

import uuid

from fastapi import status
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.timezones import utc_now
from app.modules.calendar import repository
from app.modules.calendar.models import CalendarStatusPreset
from app.modules.calendar.schemas import (
    StatusPresetCreate,
    StatusPresetRead,
    StatusPresetUpdate,
)
from app.modules.workspaces.schemas import ReorderRequest

MAX_ACTIVE_PRESETS = 20

DEFAULT_PRESETS: tuple[tuple[str, str, str, str, int], ...] = (
    ("green", "On Track", "complete", "#10b981", 0),
    ("yellow", "Partial", "partial", "#f59e0b", 1),
    ("red", "Missed", "missed", "#f43f5e", 2),
    ("neutral", "Rest / Neutral", "neutral", "#475569", 3),
)


def _to_read(row: CalendarStatusPreset) -> StatusPresetRead:
    return StatusPresetRead(
        id=row.id,
        user_id=row.user_id,
        status_key=row.status_key,
        label=row.label,
        status_kind=row.status_kind,  # type: ignore[arg-type]
        color_token=row.color_token,
        sort_order=row.sort_order,
        is_default=row.is_default,
        is_archived=row.is_archived,
        created_at_utc=row.created_at_utc,
        updated_at_utc=row.updated_at_utc,
        version=row.version,
    )


def ensure_default_presets(db: Session, user_id: uuid.UUID) -> None:
    if repository.count_all_presets(db, user_id) > 0:
        return
    now = utc_now()
    for key, label, kind, color, order in DEFAULT_PRESETS:
        db.add(
            CalendarStatusPreset(
                id=uuid.uuid4(),
                user_id=user_id,
                status_key=key,
                label=label,
                status_kind=kind,
                color_token=color,
                sort_order=order,
                is_default=True,
                is_archived=False,
                created_at_utc=now,
                updated_at_utc=now,
                version=1,
            )
        )
    db.commit()


def list_presets(
    db: Session,
    user_id: uuid.UUID,
    *,
    include_archived: bool = False,
) -> list[StatusPresetRead]:
    ensure_default_presets(db, user_id)
    rows = repository.list_presets(db, user_id, include_archived=include_archived)
    return [_to_read(r) for r in rows]


def create_preset(
    db: Session,
    user_id: uuid.UUID,
    payload: StatusPresetCreate,
) -> StatusPresetRead:
    ensure_default_presets(db, user_id)
    if repository.count_active_presets(db, user_id) >= MAX_ACTIVE_PRESETS:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="MAX_PRESETS_EXCEEDED",
            message=f"At most {MAX_ACTIVE_PRESETS} active calendar status presets are allowed.",
        )
    if repository.get_preset_by_key(db, user_id, payload.status_key) is not None:
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code="DUPLICATE_STATUS_KEY",
            message=f"Status preset key '{payload.status_key}' already exists.",
        )
    now = utc_now()
    row = CalendarStatusPreset(
        id=uuid.uuid4(),
        user_id=user_id,
        status_key=payload.status_key,
        label=payload.label,
        status_kind=payload.status_kind,
        color_token=payload.color_token,
        sort_order=payload.sort_order,
        is_default=False,
        is_archived=False,
        created_at_utc=now,
        updated_at_utc=now,
        version=1,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _to_read(row)


def update_preset(
    db: Session,
    user_id: uuid.UUID,
    preset_id: uuid.UUID,
    payload: StatusPresetUpdate,
) -> StatusPresetRead:
    row = repository.get_preset_by_id(db, user_id, preset_id)
    if row is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="PRESET_NOT_FOUND",
            message="Status preset not found.",
        )
    if row.version != payload.version:
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code="VERSION_CONFLICT",
            message="Status preset was updated elsewhere. Reload and try again.",
            details={"expected_version": payload.version, "actual_version": row.version},
        )
    if payload.label is not None:
        row.label = payload.label
    if payload.status_kind is not None:
        row.status_kind = payload.status_kind
    if payload.color_token is not None:
        row.color_token = payload.color_token
    if payload.sort_order is not None:
        row.sort_order = payload.sort_order
    row.version += 1
    row.updated_at_utc = utc_now()
    db.commit()
    db.refresh(row)
    return _to_read(row)


def archive_preset(
    db: Session,
    user_id: uuid.UUID,
    preset_id: uuid.UUID,
) -> StatusPresetRead:
    row = repository.get_preset_by_id(db, user_id, preset_id)
    if row is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="PRESET_NOT_FOUND",
            message="Status preset not found.",
        )
    row.is_archived = True
    row.version += 1
    row.updated_at_utc = utc_now()
    db.commit()
    db.refresh(row)
    return _to_read(row)


def reorder_presets(
    db: Session,
    user_id: uuid.UUID,
    payload: ReorderRequest,
) -> list[StatusPresetRead]:
    ensure_default_presets(db, user_id)
    rows = {r.id: r for r in repository.list_presets(db, user_id, include_archived=True)}
    for pid in payload.ordered_ids:
        if pid not in rows:
            raise AppError(
                status_code=status.HTTP_404_NOT_FOUND,
                code="PRESET_NOT_FOUND",
                message="Status preset not found.",
            )
    now = utc_now()
    for idx, pid in enumerate(payload.ordered_ids):
        row = rows[pid]
        if row.sort_order != idx:
            row.sort_order = idx
            row.version += 1
            row.updated_at_utc = now
    db.commit()
    return list_presets(db, user_id, include_archived=False)
