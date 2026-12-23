"""Domain service for customizable dashboard widgets (ARD-06, ARD-11)."""

import uuid
from typing import Any

from fastapi import status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.timezones import utc_now
from app.modules.dashboard import repository
from app.modules.dashboard.models import DashboardWidget
from app.modules.dashboard.schemas import WidgetCreate, WidgetRead, WidgetUpdate
from app.modules.trackers.models import Tracker
from app.modules.workspaces.models import Workspace
from app.modules.workspaces.schemas import ReorderRequest

_DEFAULT_WIDGETS: tuple[tuple[str, str, int], ...] = (
    ("score_ring", "md", 0),
    ("calendar_heatmap", "lg", 1),
    ("streak_xp", "sm", 2),
)


def _to_read(row: DashboardWidget) -> WidgetRead:
    return WidgetRead(
        id=row.id,
        user_id=row.user_id,
        widget_type=row.widget_type,  # type: ignore[arg-type]
        title_override=row.title_override,
        config_json=dict(row.config_json or {}),
        is_pinned=row.is_pinned,
        size=row.size,  # type: ignore[arg-type]
        sort_order=row.sort_order,
        created_at_utc=row.created_at_utc,
        updated_at_utc=row.updated_at_utc,
        version=row.version,
    )


def _validate_widget_config_targets(
    db: Session,
    user_id: uuid.UUID,
    config_json: dict[str, Any],
) -> None:
    raw_tid = config_json.get("tracker_id")
    if raw_tid is not None:
        try:
            tid = uuid.UUID(str(raw_tid))
        except ValueError as exc:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message="config_json.tracker_id must be a valid UUID.",
            ) from exc
        tracker = db.scalar(select(Tracker).where(Tracker.user_id == user_id, Tracker.id == tid))
        if tracker is None:
            raise AppError(
                status_code=status.HTTP_404_NOT_FOUND,
                code="TRACKER_NOT_FOUND",
                message="Referenced tracker not found.",
            )
        if tracker.visibility == "private":
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="PRIVATE_TRACKER_DISALLOWED_ON_DASHBOARD",
                message="Private trackers cannot be pinned or displayed on the Dashboard.",
            )

    raw_wid = config_json.get("workspace_id")
    if raw_wid is not None:
        try:
            wid = uuid.UUID(str(raw_wid))
        except ValueError as exc:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message="config_json.workspace_id must be a valid UUID.",
            ) from exc
        ws = db.scalar(select(Workspace).where(Workspace.user_id == user_id, Workspace.id == wid))
        if ws is None:
            raise AppError(
                status_code=status.HTTP_404_NOT_FOUND,
                code="WORKSPACE_NOT_FOUND",
                message="Referenced workspace not found.",
            )


def _ensure_starter_widgets(db: Session, user_id: uuid.UUID) -> None:
    if repository.count_widgets(db, user_id) > 0:
        return
    now = utc_now()
    for w_type, size, order in _DEFAULT_WIDGETS:
        db.add(
            DashboardWidget(
                id=uuid.uuid4(),
                user_id=user_id,
                widget_type=w_type,
                title_override=None,
                config_json={},
                is_pinned=False,
                size=size,
                sort_order=order,
                created_at_utc=now,
                updated_at_utc=now,
                version=1,
            )
        )
    db.commit()


def remove_widgets_for_tracker(
    db: Session,
    user_id: uuid.UUID,
    tracker_id: uuid.UUID,
) -> int:
    """Delete dashboard widgets referencing tracker_id without committing (caller owns tx)."""
    tid_str = str(tracker_id)
    removed = 0
    for widget in repository.list_widgets(db, user_id):
        if str((widget.config_json or {}).get("tracker_id", "")) == tid_str:
            db.delete(widget)
            removed += 1
    return removed


def list_widgets(db: Session, user_id: uuid.UUID) -> list[WidgetRead]:
    _ensure_starter_widgets(db, user_id)
    private_tracker_ids = {
        str(tid)
        for tid in db.scalars(
            select(Tracker.id).where(
                Tracker.user_id == user_id,
                Tracker.visibility == "private",
            )
        ).all()
    }
    rows = repository.list_widgets(db, user_id)
    return [
        _to_read(r)
        for r in rows
        if str((r.config_json or {}).get("tracker_id", "")) not in private_tracker_ids
    ]


def create_widget(db: Session, user_id: uuid.UUID, payload: WidgetCreate) -> WidgetRead:
    _validate_widget_config_targets(db, user_id, payload.config_json)
    now = utc_now()
    row = DashboardWidget(
        id=uuid.uuid4(),
        user_id=user_id,
        widget_type=payload.widget_type,
        title_override=payload.title_override,
        config_json=payload.config_json,
        is_pinned=payload.is_pinned,
        size=payload.size,
        sort_order=payload.sort_order,
        created_at_utc=now,
        updated_at_utc=now,
        version=1,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _to_read(row)


def update_widget(
    db: Session,
    user_id: uuid.UUID,
    widget_id: uuid.UUID,
    payload: WidgetUpdate,
) -> WidgetRead:
    row = repository.get_widget_by_id(db, user_id, widget_id)
    if row is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="WIDGET_NOT_FOUND",
            message="Dashboard widget not found.",
        )
    if row.version != payload.version:
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code="VERSION_CONFLICT",
            message="Widget was updated elsewhere. Reload and try again.",
            details={"expected_version": payload.version, "actual_version": row.version},
        )
    if payload.config_json is not None:
        _validate_widget_config_targets(db, user_id, payload.config_json)
        row.config_json = payload.config_json
    if "title_override" in payload.model_fields_set:
        row.title_override = payload.title_override
    if payload.is_pinned is not None:
        row.is_pinned = payload.is_pinned
    if payload.size is not None:
        row.size = payload.size
    if payload.sort_order is not None:
        row.sort_order = payload.sort_order
    row.version += 1
    row.updated_at_utc = utc_now()
    db.commit()
    db.refresh(row)
    return _to_read(row)


def delete_widget(db: Session, user_id: uuid.UUID, widget_id: uuid.UUID) -> None:
    row = repository.get_widget_by_id(db, user_id, widget_id)
    if row is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="WIDGET_NOT_FOUND",
            message="Dashboard widget not found.",
        )
    db.delete(row)
    db.commit()


def reorder_widgets(
    db: Session,
    user_id: uuid.UUID,
    payload: ReorderRequest,
) -> list[WidgetRead]:
    rows = {w.id: w for w in repository.list_widgets(db, user_id)}
    for wid in payload.ordered_ids:
        if wid not in rows:
            raise AppError(
                status_code=status.HTTP_404_NOT_FOUND,
                code="WIDGET_NOT_FOUND",
                message="Dashboard widget not found.",
            )
    now = utc_now()
    for idx, wid in enumerate(payload.ordered_ids):
        w = rows[wid]
        if w.sort_order != idx:
            w.sort_order = idx
            w.version += 1
            w.updated_at_utc = now
    db.commit()
    return [_to_read(r) for r in repository.list_widgets(db, user_id)]
