"""SQLAlchemy model for append-only gamification events (DATABASE.md §3.4 #19)."""

import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.timezones import utc_now
from app.models.base import Base, UTCDateTime


class GamificationEvent(Base):
    """Append-only, idempotent XP, streak, milestone & achievement reward ledger."""

    __tablename__ = "gamification_events"
    __table_args__ = (
        CheckConstraint(
            "event_type IN ('daily_xp','streak_bonus','milestone_bonus',"
            "'achievement','manual_adjust')",
            name="event_type",
        ),
        CheckConstraint("xp_delta >= 0", name="xp_delta"),
        UniqueConstraint("user_id", "code", name="uq_gamification_user_code"),
        Index("idx_gamification_user_date", "user_id", "record_date"),
        Index("idx_gamification_user_type_created", "user_id", "event_type", "created_at_utc"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    record_date: Mapped[date] = mapped_column(Date, nullable=False)
    event_type: Mapped[str] = mapped_column(String(25), nullable=False)
    code: Mapped[str] = mapped_column(String(60), nullable=False)
    xp_delta: Mapped[int] = mapped_column(Integer, nullable=False)
    metadata_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    created_at_utc: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, default=utc_now)
