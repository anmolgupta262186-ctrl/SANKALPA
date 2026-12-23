import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
    false,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.timezones import utc_now
from app.models.base import Base, UTCDateTime


class Workspace(Base):
    """User-created workspace modules separate from Core System (DATABASE.md §3.2 #6)."""

    __tablename__ = "workspaces"
    __table_args__ = (
        UniqueConstraint("user_id", "slug", name="uq_workspaces_user_slug"),
        Index("idx_workspaces_user_order", "user_id", "is_archived", "sort_order"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    slug: Mapped[str] = mapped_column(String(80), nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str | None] = mapped_column(String(280), nullable=True)
    icon: Mapped[str] = mapped_column(
        String(40), nullable=False, default="folder", server_default=text("'folder'")
    )
    color_token: Mapped[str] = mapped_column(
        String(24), nullable=False, default="indigo", server_default=text("'indigo'")
    )
    sort_order: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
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


class TrackerCategory(Base):
    """Workspace-bound categories with max 1-level subcategories (ARD-03, DATABASE.md §3.2 #7)."""

    __tablename__ = "tracker_categories"
    __table_args__ = (
        Index(
            "idx_tracker_categories_ws",
            "user_id",
            "workspace_id",
            "parent_category_id",
            "sort_order",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    parent_category_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("tracker_categories.id", ondelete="SET NULL"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    icon: Mapped[str] = mapped_column(
        String(40), nullable=False, default="tag", server_default=text("'tag'")
    )
    color_token: Mapped[str] = mapped_column(
        String(24), nullable=False, default="slate", server_default=text("'slate'")
    )
    sort_order: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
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
