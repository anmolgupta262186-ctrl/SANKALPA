"""SQLAlchemy repository for dashboard widgets (strictly user_id scoped)."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.dashboard.models import DashboardWidget


def list_widgets(db: Session, user_id: uuid.UUID) -> list[DashboardWidget]:
    return list(
        db.scalars(
            select(DashboardWidget)
            .where(DashboardWidget.user_id == user_id)
            .order_by(
                DashboardWidget.is_pinned.desc(),
                DashboardWidget.sort_order.asc(),
                DashboardWidget.created_at_utc.asc(),
            )
        ).all()
    )


def count_widgets(db: Session, user_id: uuid.UUID) -> int:
    cnt = db.scalar(
        select(func.count()).select_from(DashboardWidget).where(DashboardWidget.user_id == user_id)
    )
    return int(cnt or 0)


def get_widget_by_id(
    db: Session,
    user_id: uuid.UUID,
    widget_id: uuid.UUID,
) -> DashboardWidget | None:
    return db.scalar(
        select(DashboardWidget).where(
            DashboardWidget.user_id == user_id,
            DashboardWidget.id == widget_id,
        )
    )
