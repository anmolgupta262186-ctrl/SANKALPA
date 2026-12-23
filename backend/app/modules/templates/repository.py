"""SQLAlchemy repository for tracker templates."""

import uuid

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.modules.templates.models import TrackerTemplate


def list_templates(
    db: Session,
    user_id: uuid.UUID,
    *,
    scope: str | None = None,
    include_archived: bool = False,
) -> list[TrackerTemplate]:
    stmt = select(TrackerTemplate)
    if scope == "system_starter":
        stmt = stmt.where(TrackerTemplate.scope == "system_starter")
    elif scope == "user_custom":
        stmt = stmt.where(
            TrackerTemplate.scope == "user_custom",
            TrackerTemplate.user_id == user_id,
        )
    else:
        stmt = stmt.where(
            or_(
                TrackerTemplate.scope == "system_starter",
                TrackerTemplate.user_id == user_id,
            )
        )
    if not include_archived:
        stmt = stmt.where(TrackerTemplate.is_archived.is_(False))
    stmt = stmt.order_by(TrackerTemplate.scope.asc(), TrackerTemplate.name.asc())
    return list(db.scalars(stmt).all())


def get_template_for_user(
    db: Session,
    user_id: uuid.UUID,
    template_id: uuid.UUID,
) -> TrackerTemplate | None:
    return db.scalar(
        select(TrackerTemplate).where(
            TrackerTemplate.id == template_id,
            or_(
                TrackerTemplate.scope == "system_starter",
                TrackerTemplate.user_id == user_id,
            ),
        )
    )


def get_user_template_by_key(
    db: Session,
    user_id: uuid.UUID,
    template_key: str,
) -> TrackerTemplate | None:
    return db.scalar(
        select(TrackerTemplate).where(
            TrackerTemplate.scope == "user_custom",
            TrackerTemplate.user_id == user_id,
            TrackerTemplate.template_key == template_key,
        )
    )
