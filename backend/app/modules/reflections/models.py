import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    false,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.timezones import utc_now
from app.models.base import Base, UTCDateTime


class Reflection(Base):
    """Core System daily/weekly/monthly reflections (DATABASE.md §3.3 #18)."""

    __tablename__ = "reflections"
    __table_args__ = (
        CheckConstraint("period_type IN ('daily','weekly','monthly')", name="period_type"),
        CheckConstraint(
            "mood_rating IS NULL OR (mood_rating BETWEEN 1 AND 5)",
            name="mood_rating",
        ),
        CheckConstraint(
            "energy_rating IS NULL OR (energy_rating BETWEEN 1 AND 5)",
            name="energy_rating",
        ),
        UniqueConstraint("user_id", "period_type", "period_key", name="uq_reflections_user_period"),
        Index("idx_reflections_user_type_key", "user_id", "period_type", "period_key"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    period_type: Mapped[str] = mapped_column(String(10), nullable=False)
    period_key: Mapped[str] = mapped_column(String(10), nullable=False)
    mood_rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    energy_rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    wins_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    friction_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    next_focus_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    missed_targets_json: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON, nullable=True)
    freeform_markdown: Mapped[str | None] = mapped_column(Text, nullable=True)
    honesty_check_completed: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
    )
    created_at_utc: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, default=utc_now)
    updated_at_utc: Mapped[datetime] = mapped_column(
        UTCDateTime, nullable=False, default=utc_now, onupdate=utc_now
    )
    version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default=text("1")
    )
