"""Domain service for workspaces and 1-level categories (ARD-03, ARD-14, Q5)."""

import uuid

from fastapi import status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.timezones import utc_now
from app.modules.dashboard.models import DashboardWidget
from app.modules.workspaces import repository
from app.modules.workspaces.constants import RESERVED_CORE_SLUGS, SLUG_RE, normalize_slug
from app.modules.workspaces.models import TrackerCategory, Workspace
from app.modules.workspaces.schemas import (
    CategoryCreate,
    CategoryRead,
    CategoryUpdate,
    ReorderRequest,
    WorkspaceCreate,
    WorkspaceRead,
    WorkspaceUpdate,
)


def _to_workspace_read(row: Workspace, tracker_count: int = 0) -> WorkspaceRead:
    return WorkspaceRead(
        id=row.id,
        user_id=row.user_id,
        slug=row.slug,
        name=row.name,
        description=row.description,
        icon=row.icon,
        color_token=row.color_token,
        sort_order=row.sort_order,
        is_archived=row.is_archived,
        tracker_count=tracker_count,
        created_at_utc=row.created_at_utc,
        updated_at_utc=row.updated_at_utc,
        version=row.version,
    )


def _to_category_read(row: TrackerCategory) -> CategoryRead:
    return CategoryRead(
        id=row.id,
        user_id=row.user_id,
        workspace_id=row.workspace_id,
        parent_category_id=row.parent_category_id,
        name=row.name,
        icon=row.icon,
        color_token=row.color_token,
        sort_order=row.sort_order,
        is_archived=row.is_archived,
        created_at_utc=row.created_at_utc,
        updated_at_utc=row.updated_at_utc,
        version=row.version,
    )


def _assert_slug_allowed(slug: str) -> None:
    if slug.lower() in RESERVED_CORE_SLUGS:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="RESERVED_SLUG",
            message=f"Workspace slug '{slug}' is reserved by a Core System route.",
        )


def validate_workspace_slug(slug: str) -> str:
    """Normalize and validate a workspace slug against format and reserved core routes."""
    normalized = normalize_slug(slug)
    _assert_slug_allowed(normalized)
    if not (2 <= len(normalized) <= 80) or not SLUG_RE.match(normalized):
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message=(
                "Workspace slug must be 2-80 lowercase letters, digits, and single hyphens only."
            ),
        )
    return normalized


def list_workspaces(
    db: Session,
    user_id: uuid.UUID,
    *,
    include_archived: bool = False,
) -> list[WorkspaceRead]:
    rows = repository.list_workspaces(db, user_id, include_archived=include_archived)
    counts = repository.count_standard_active_trackers_by_workspace(db, user_id)
    return [_to_workspace_read(row, counts.get(row.id, 0)) for row in rows]


def get_workspace(
    db: Session,
    user_id: uuid.UUID,
    workspace_id: uuid.UUID,
) -> WorkspaceRead:
    row = repository.get_workspace_by_id(db, user_id, workspace_id)
    if row is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="WORKSPACE_NOT_FOUND",
            message="Workspace not found.",
        )
    count = repository.count_standard_active_trackers_in_workspace(db, user_id, row.id)
    return _to_workspace_read(row, count)


def get_workspace_model(
    db: Session,
    user_id: uuid.UUID,
    workspace_id: uuid.UUID,
) -> Workspace | None:
    return repository.get_workspace_by_id(db, user_id, workspace_id)


def get_category_model(
    db: Session,
    user_id: uuid.UUID,
    category_id: uuid.UUID,
) -> TrackerCategory | None:
    return repository.get_category_by_id(db, user_id, category_id)


def get_workspace_by_slug(
    db: Session,
    user_id: uuid.UUID,
    slug: str,
) -> Workspace | None:
    return repository.get_workspace_by_slug(db, user_id, slug.strip().lower())


def create_workspace(
    db: Session,
    user_id: uuid.UUID,
    payload: WorkspaceCreate,
) -> WorkspaceRead:
    slug = validate_workspace_slug(payload.slug)
    existing = repository.get_workspace_by_slug(db, user_id, slug)
    if existing is not None:
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code="DUPLICATE_SLUG",
            message=f"A workspace with slug '{slug}' already exists.",
        )
    now = utc_now()
    row = Workspace(
        id=uuid.uuid4(),
        user_id=user_id,
        slug=slug,
        name=payload.name,
        description=payload.description,
        icon=payload.icon,
        color_token=payload.color_token,
        sort_order=payload.sort_order,
        is_archived=False,
        created_at_utc=now,
        updated_at_utc=now,
        version=1,
    )
    repository.create_workspace(db, row)
    db.commit()
    db.refresh(row)
    return _to_workspace_read(row, 0)


def update_workspace(
    db: Session,
    user_id: uuid.UUID,
    workspace_id: uuid.UUID,
    payload: WorkspaceUpdate,
) -> WorkspaceRead:
    row = repository.get_workspace_by_id(db, user_id, workspace_id)
    if row is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="WORKSPACE_NOT_FOUND",
            message="Workspace not found.",
        )
    if row.version != payload.version:
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code="VERSION_CONFLICT",
            message="Workspace was updated elsewhere. Reload and try again.",
            details={"expected_version": payload.version, "actual_version": row.version},
        )
    if payload.slug is not None and payload.slug != row.slug:
        slug = validate_workspace_slug(payload.slug)
        clash = repository.get_workspace_by_slug(db, user_id, slug)
        if clash is not None and clash.id != row.id:
            raise AppError(
                status_code=status.HTTP_409_CONFLICT,
                code="DUPLICATE_SLUG",
                message=f"A workspace with slug '{slug}' already exists.",
            )
        row.slug = slug
    if payload.name is not None:
        row.name = payload.name
    if "description" in payload.model_fields_set:
        row.description = payload.description
    if payload.icon is not None:
        row.icon = payload.icon
    if payload.color_token is not None:
        row.color_token = payload.color_token
    if payload.sort_order is not None:
        row.sort_order = payload.sort_order
    row.version += 1
    row.updated_at_utc = utc_now()
    db.commit()
    db.refresh(row)
    count = repository.count_standard_active_trackers_in_workspace(db, user_id, row.id)
    return _to_workspace_read(row, count)


def set_workspace_archived(
    db: Session,
    user_id: uuid.UUID,
    workspace_id: uuid.UUID,
    *,
    archived: bool,
) -> WorkspaceRead:
    row = repository.get_workspace_by_id(db, user_id, workspace_id)
    if row is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="WORKSPACE_NOT_FOUND",
            message="Workspace not found.",
        )
    row.is_archived = archived
    row.version += 1
    row.updated_at_utc = utc_now()
    db.commit()
    db.refresh(row)
    count = repository.count_standard_active_trackers_in_workspace(db, user_id, row.id)
    return _to_workspace_read(row, count)


def delete_workspace(
    db: Session,
    user_id: uuid.UUID,
    workspace_id: uuid.UUID,
) -> None:
    """Delete an empty workspace only; never force-deletes trackers (ARD-14 / Q5)."""
    row = repository.get_workspace_by_id(db, user_id, workspace_id)
    if row is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="WORKSPACE_NOT_FOUND",
            message="Workspace not found.",
        )
    tracker_count = repository.count_trackers_in_workspace(db, user_id, workspace_id)
    if tracker_count > 0:
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code="WORKSPACE_NOT_EMPTY",
            message=(
                f"Workspace still has {tracker_count} assigned tracker(s). "
                "Archive the workspace or move/delete its trackers first."
            ),
            details={"tracker_count": tracker_count},
        )
    # Remove any dashboard widgets targeting this workspace transactionally.
    ws_id_str = str(workspace_id)
    widgets = db.scalars(select(DashboardWidget).where(DashboardWidget.user_id == user_id)).all()
    for widget in widgets:
        if str(widget.config_json.get("workspace_id", "")) == ws_id_str:
            db.delete(widget)
    repository.delete_workspace(db, row)
    db.commit()


def reorder_workspaces(
    db: Session,
    user_id: uuid.UUID,
    payload: ReorderRequest,
) -> list[WorkspaceRead]:
    rows = {r.id: r for r in repository.list_workspaces(db, user_id, include_archived=True)}
    for ws_id in payload.ordered_ids:
        if ws_id not in rows:
            raise AppError(
                status_code=status.HTTP_404_NOT_FOUND,
                code="WORKSPACE_NOT_FOUND",
                message="Workspace not found.",
            )
    now = utc_now()
    for idx, ws_id in enumerate(payload.ordered_ids):
        row = rows[ws_id]
        if row.sort_order != idx:
            row.sort_order = idx
            row.version += 1
            row.updated_at_utc = now
    db.commit()
    return list_workspaces(db, user_id, include_archived=False)


def _validate_parent_category(
    db: Session,
    user_id: uuid.UUID,
    workspace_id: uuid.UUID,
    parent_category_id: uuid.UUID,
    *,
    self_id: uuid.UUID | None = None,
) -> None:
    if self_id is not None and parent_category_id == self_id:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="CATEGORY_CYCLE",
            message="A category cannot be its own parent.",
        )
    parent = repository.get_category_by_id(db, user_id, parent_category_id)
    if parent is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="PARENT_CATEGORY_NOT_FOUND",
            message="Parent category not found.",
        )
    if parent.workspace_id != workspace_id:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="CATEGORY_WORKSPACE_MISMATCH",
            message="Parent category must belong to the same workspace.",
        )
    if parent.parent_category_id is not None:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="MAX_CATEGORY_DEPTH",
            message="Subcategories can only be nested 1 level deep.",
        )
    if self_id is not None and repository.count_child_categories(db, user_id, self_id) > 0:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="CATEGORY_CYCLE",
            message="Cannot nest a category that already contains subcategories.",
        )


def list_categories(
    db: Session,
    user_id: uuid.UUID,
    workspace_id: uuid.UUID,
    *,
    include_archived: bool = False,
) -> list[CategoryRead]:
    ws = repository.get_workspace_by_id(db, user_id, workspace_id)
    if ws is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="WORKSPACE_NOT_FOUND",
            message="Workspace not found.",
        )
    rows = repository.list_categories(db, user_id, workspace_id, include_archived=include_archived)
    return [_to_category_read(r) for r in rows]


def create_category(
    db: Session,
    user_id: uuid.UUID,
    workspace_id: uuid.UUID,
    payload: CategoryCreate,
) -> CategoryRead:
    ws = repository.get_workspace_by_id(db, user_id, workspace_id)
    if ws is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="WORKSPACE_NOT_FOUND",
            message="Workspace not found.",
        )
    if payload.parent_category_id is not None:
        _validate_parent_category(db, user_id, workspace_id, payload.parent_category_id)
    now = utc_now()
    row = TrackerCategory(
        id=uuid.uuid4(),
        user_id=user_id,
        workspace_id=workspace_id,
        parent_category_id=payload.parent_category_id,
        name=payload.name,
        icon=payload.icon,
        color_token=payload.color_token,
        sort_order=payload.sort_order,
        is_archived=False,
        created_at_utc=now,
        updated_at_utc=now,
        version=1,
    )
    repository.create_category(db, row)
    db.commit()
    db.refresh(row)
    return _to_category_read(row)


def update_category(
    db: Session,
    user_id: uuid.UUID,
    category_id: uuid.UUID,
    payload: CategoryUpdate,
) -> CategoryRead:
    row = repository.get_category_by_id(db, user_id, category_id)
    if row is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="CATEGORY_NOT_FOUND",
            message="Category not found.",
        )
    if row.version != payload.version:
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code="VERSION_CONFLICT",
            message="Category was updated elsewhere. Reload and try again.",
            details={"expected_version": payload.version, "actual_version": row.version},
        )
    if "parent_category_id" in payload.model_fields_set:
        if payload.parent_category_id is not None:
            _validate_parent_category(
                db,
                user_id,
                row.workspace_id,
                payload.parent_category_id,
                self_id=row.id,
            )
        row.parent_category_id = payload.parent_category_id
    if payload.name is not None:
        row.name = payload.name
    if payload.icon is not None:
        row.icon = payload.icon
    if payload.color_token is not None:
        row.color_token = payload.color_token
    if payload.sort_order is not None:
        row.sort_order = payload.sort_order
    row.version += 1
    row.updated_at_utc = utc_now()
    db.commit()
    db.refresh(row)
    return _to_category_read(row)


def set_category_archived(
    db: Session,
    user_id: uuid.UUID,
    category_id: uuid.UUID,
    *,
    archived: bool,
) -> CategoryRead:
    row = repository.get_category_by_id(db, user_id, category_id)
    if row is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="CATEGORY_NOT_FOUND",
            message="Category not found.",
        )
    row.is_archived = archived
    row.version += 1
    row.updated_at_utc = utc_now()
    db.commit()
    db.refresh(row)
    return _to_category_read(row)


def delete_category(
    db: Session,
    user_id: uuid.UUID,
    category_id: uuid.UUID,
) -> None:
    """Delete category safely — ON DELETE SET NULL preserves trackers & child subcategories."""
    row = repository.get_category_by_id(db, user_id, category_id)
    if row is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="CATEGORY_NOT_FOUND",
            message="Category not found.",
        )
    repository.delete_category(db, row)
    db.commit()
