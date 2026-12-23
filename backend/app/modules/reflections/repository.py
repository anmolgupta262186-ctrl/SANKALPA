"""SQLAlchemy repository for reflections — always scoped by user_id."""

import uuid

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.modules.reflections.models import Reflection


def get_by_period(
    db: Session,
    user_id: uuid.UUID,
    period_type: str,
    period_key: str,
) -> Reflection | None:
    return db.scalar(
        select(Reflection).where(
            Reflection.user_id == user_id,
            Reflection.period_type == period_type,
            Reflection.period_key == period_key,
        )
    )


def list_reflections(
    db: Session,
    user_id: uuid.UUID,
    *,
    period_type: str | None = None,
    from_key: str | None = None,
    to_key: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[Reflection]:
    stmt = select(Reflection).where(Reflection.user_id == user_id)
    if period_type is not None:
        stmt = stmt.where(Reflection.period_type == period_type)
    if from_key is not None:
        stmt = stmt.where(Reflection.period_key >= from_key)
    if to_key is not None:
        stmt = stmt.where(Reflection.period_key <= to_key)
    stmt = stmt.order_by(Reflection.period_key.desc()).limit(limit).offset(offset)
    return list(db.scalars(stmt).all())


def search_reflections(
    db: Session,
    user_id: uuid.UUID,
    query: str,
    *,
    period_type: str | None = None,
    limit: int = 30,
) -> list[Reflection]:
    pattern = f"%{query}%"
    stmt = select(Reflection).where(
        Reflection.user_id == user_id,
        or_(
            Reflection.wins_text.ilike(pattern),
            Reflection.friction_text.ilike(pattern),
            Reflection.next_focus_text.ilike(pattern),
            Reflection.freeform_markdown.ilike(pattern),
            Reflection.period_key.ilike(pattern),
        ),
    )
    if period_type is not None:
        stmt = stmt.where(Reflection.period_type == period_type)
    stmt = stmt.order_by(Reflection.period_key.desc()).limit(limit)
    return list(db.scalars(stmt).all())
