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
    Uuid,
    false,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.timezones import utc_now
from app.models.base import Base, UTCDateTime


class TrackerTemplate(Base):
    """System starter and user-saved reusable tracker templates (DATABASE.md §3.2 #12)."""

    __tablename__ = "tracker_templates"
    __table_args__ = (
        CheckConstraint("scope IN ('system_starter','user_custom')", name="scope"),
        CheckConstraint(
            "(scope = 'system_starter' AND user_id IS NULL) OR "
            "(scope = 'user_custom' AND user_id IS NOT NULL)",
            name="scope_user",
        ),
        Index(
            "uq_tracker_templates_system_key",
            "template_key",
            unique=True,
            sqlite_where=text("scope = 'system_starter'"),
            postgresql_where=text("scope = 'system_starter'"),
        ),
        Index(
            "uq_tracker_templates_user_key",
            "user_id",
            "template_key",
            unique=True,
            sqlite_where=text("scope = 'user_custom'"),
            postgresql_where=text("scope = 'user_custom'"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    template_key: Mapped[str] = mapped_column(String(64), nullable=False)
    scope: Mapped[str] = mapped_column(String(20), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(String(400), nullable=True)
    icon: Mapped[str] = mapped_column(String(40), nullable=False)
    suggested_workspace_name: Mapped[str | None] = mapped_column(String(80), nullable=True)
    definition_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    is_archived: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
    )
    created_at_utc: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, default=utc_now)
    updated_at_utc: Mapped[datetime] = mapped_column(
        UTCDateTime, nullable=False, default=utc_now, onupdate=utc_now
    )
    version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default=text("1")
    )
