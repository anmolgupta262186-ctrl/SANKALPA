"""SQLAlchemy repository for workspaces and categories (strictly user_id scoped)."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.trackers.models import Tracker
from app.modules.workspaces.models import TrackerCategory, Workspace


def list_workspaces(
    db: Session,
    user_id: uuid.UUID,
    *,
    include_archived: bool = False,
) -> list[Workspace]:
    stmt = select(Workspace).where(Workspace.user_id == user_id)
    if not include_archived:
        stmt = stmt.where(Workspace.is_archived.is_(False))
    stmt = stmt.order_by(Workspace.sort_order.asc(), Workspace.created_at_utc.asc())
    return list(db.scalars(stmt).all())


def get_workspace_by_id(
    db: Session,
    user_id: uuid.UUID,
    workspace_id: uuid.UUID,
) -> Workspace | None:
    return db.scalar(
        select(Workspace).where(
            Workspace.user_id == user_id,
            Workspace.id == workspace_id,
        )
    )


def get_workspace_by_slug(
    db: Session,
    user_id: uuid.UUID,
    slug: str,
) -> Workspace | None:
    return db.scalar(
        select(Workspace).where(
            Workspace.user_id == user_id,
            Workspace.slug == slug,
        )
    )


def count_trackers_in_workspace(
    db: Session,
    user_id: uuid.UUID,
    workspace_id: uuid.UUID,
) -> int:
    """Count ALL assigned trackers (incl. private/archived) strictly for delete_workspace guard."""
    count = db.scalar(
        select(func.count())
        .select_from(Tracker)
        .where(
            Tracker.user_id == user_id,
            Tracker.workspace_id == workspace_id,
        )
    )
    return int(count or 0)


def count_standard_active_trackers_in_workspace(
    db: Session,
    user_id: uuid.UUID,
    workspace_id: uuid.UUID,
) -> int:
    """Count active, standard trackers in one workspace (matches list_workspaces semantics)."""
    count = db.scalar(
        select(func.count())
        .select_from(Tracker)
        .where(
            Tracker.user_id == user_id,
            Tracker.workspace_id == workspace_id,
            Tracker.is_archived.is_(False),
            Tracker.visibility == "standard",
        )
    )
    return int(count or 0)


def count_standard_active_trackers_by_workspace(
    db: Session,
    user_id: uuid.UUID,
) -> dict[uuid.UUID, int]:
    rows = db.execute(
        select(Tracker.workspace_id, func.count())
        .where(
            Tracker.user_id == user_id,
            Tracker.workspace_id.is_not(None),
            Tracker.is_archived.is_(False),
            Tracker.visibility == "standard",
        )
        .group_by(Tracker.workspace_id)
    ).all()
    return {ws_id: int(cnt) for ws_id, cnt in rows if ws_id is not None}


def create_workspace(db: Session, row: Workspace) -> Workspace:
    db.add(row)
    return row


def delete_workspace(db: Session, row: Workspace) -> None:
    db.delete(row)


def list_categories(
    db: Session,
    user_id: uuid.UUID,
    workspace_id: uuid.UUID,
    *,
    include_archived: bool = False,
) -> list[TrackerCategory]:
    stmt = select(TrackerCategory).where(
        TrackerCategory.user_id == user_id,
        TrackerCategory.workspace_id == workspace_id,
    )
    if not include_archived:
        stmt = stmt.where(TrackerCategory.is_archived.is_(False))
    stmt = stmt.order_by(TrackerCategory.sort_order.asc(), TrackerCategory.created_at_utc.asc())
    return list(db.scalars(stmt).all())


def get_category_by_id(
    db: Session,
    user_id: uuid.UUID,
    category_id: uuid.UUID,
) -> TrackerCategory | None:
    return db.scalar(
        select(TrackerCategory).where(
            TrackerCategory.user_id == user_id,
            TrackerCategory.id == category_id,
        )
    )


def count_child_categories(
    db: Session,
    user_id: uuid.UUID,
    category_id: uuid.UUID,
) -> int:
    count = db.scalar(
        select(func.count())
        .select_from(TrackerCategory)
        .where(
            TrackerCategory.user_id == user_id,
            TrackerCategory.parent_category_id == category_id,
        )
    )
    return int(count or 0)


def create_category(db: Session, row: TrackerCategory) -> TrackerCategory:
    db.add(row)
    return row


def delete_category(db: Session, row: TrackerCategory) -> None:
    db.delete(row)
