import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    Integer,
    Numeric,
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


class TrackerDailySummary(Base):
    """Materialized rebuildable calendar & heatmap summary index (DATABASE.md §3.2 #11)."""

    __tablename__ = "tracker_daily_summaries"
    __table_args__ = (
        CheckConstraint("entry_count >= 0", name="entry_count"),
        CheckConstraint(
            "completion_ratio IS NULL OR (completion_ratio >= 0 AND completion_ratio <= 1)",
            name="completion_ratio",
        ),
        CheckConstraint(
            "status_kind IN ('complete','partial','missed','neutral','unlogged')",
            name="status_kind",
        ),
        CheckConstraint(
            "status_source IN ('entry','manual_mark','exemption','unlogged')",
            name="status_source",
        ),
        UniqueConstraint("user_id", "tracker_id", "record_date", name="uq_tds_user_tracker_date"),
        Index("idx_tds_user_date", "user_id", "record_date"),
        Index("idx_tds_tracker_date", "user_id", "tracker_id", "record_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    tracker_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("trackers.id", ondelete="CASCADE"), nullable=False
    )
    record_date: Mapped[date] = mapped_column(Date, nullable=False)
    is_scheduled: Mapped[bool] = mapped_column(Boolean, nullable=False)
    is_exempt: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
    )
    entry_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    aggregated_value: Mapped[Decimal | None] = mapped_column(Numeric(14, 4), nullable=True)
    field_aggregates_json: Mapped[dict[str, Any] | None] = mapped_column(
        JSON, nullable=True, default=dict
    )
    target_value: Mapped[Decimal | None] = mapped_column(Numeric(14, 4), nullable=True)
    completion_ratio: Mapped[Decimal | None] = mapped_column(Numeric(5, 4), nullable=True)
    status_key: Mapped[str] = mapped_column(String(40), nullable=False)
    status_label_snapshot: Mapped[str] = mapped_column(String(60), nullable=False)
    status_kind: Mapped[str] = mapped_column(String(20), nullable=False)
    status_source: Mapped[str] = mapped_column(
        String(20), nullable=False, default="unlogged", server_default=text("'unlogged'")
    )
    status_color_token: Mapped[str] = mapped_column(String(24), nullable=False)
    computed_rating: Mapped[Decimal | None] = mapped_column(Numeric(8, 2), nullable=True)
    rating_scale_max: Mapped[Decimal | None] = mapped_column(Numeric(8, 2), nullable=True)
    rating_explanation_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    updated_at_utc: Mapped[datetime] = mapped_column(
        UTCDateTime, nullable=False, default=utc_now, onupdate=utc_now
    )


class CalendarStatusPreset(Base):
    """User-customizable calendar status presets (ARD-10, DATABASE.md §3.2 #14)."""

    __tablename__ = "calendar_status_presets"
    __table_args__ = (
        CheckConstraint(
            "status_kind IN ('complete','partial','missed','neutral')",
            name="status_kind",
        ),
        UniqueConstraint("user_id", "status_key", name="uq_calendar_status_presets_user_key"),
        Index("idx_csp_user_order", "user_id", "is_archived", "sort_order"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    status_key: Mapped[str] = mapped_column(String(40), nullable=False)
    label: Mapped[str] = mapped_column(String(60), nullable=False)
    status_kind: Mapped[str] = mapped_column(String(20), nullable=False)
    color_token: Mapped[str] = mapped_column(String(24), nullable=False)
    sort_order: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    is_default: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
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


class CalendarDayMark(Base):
    """Overall (zero-tracker) and per-tracker manual calendar marks (ARD-10, DATABASE.md §3.2)."""

    __tablename__ = "calendar_day_marks"
    __table_args__ = (
        CheckConstraint("scope_type IN ('overall','tracker')", name="scope_type"),
        CheckConstraint(
            "status_kind IN ('complete','partial','missed','neutral')",
            name="status_kind",
        ),
        CheckConstraint(
            "(scope_type = 'overall' AND tracker_id IS NULL) OR "
            "(scope_type = 'tracker' AND tracker_id IS NOT NULL)",
            name="scope_tracker",
        ),
        Index(
            "uq_calendar_day_marks_overall",
            "user_id",
            "record_date",
            unique=True,
            sqlite_where=text("scope_type = 'overall'"),
            postgresql_where=text("scope_type = 'overall'"),
        ),
        Index(
            "uq_calendar_day_marks_tracker",
            "user_id",
            "tracker_id",
            "record_date",
            unique=True,
            sqlite_where=text("scope_type = 'tracker'"),
            postgresql_where=text("scope_type = 'tracker'"),
        ),
        Index("idx_cdm_user_date", "user_id", "record_date"),
        Index("idx_cdm_tracker_date", "user_id", "tracker_id", "record_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    record_date: Mapped[date] = mapped_column(Date, nullable=False)
    scope_type: Mapped[str] = mapped_column(String(20), nullable=False)
    tracker_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("trackers.id", ondelete="CASCADE"), nullable=True
    )
    preset_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("calendar_status_presets.id", ondelete="SET NULL"), nullable=True
    )
    status_key: Mapped[str] = mapped_column(String(40), nullable=False)
    status_kind: Mapped[str] = mapped_column(String(20), nullable=False)
    status_label_snapshot: Mapped[str] = mapped_column(String(60), nullable=False)
    color_token_snapshot: Mapped[str] = mapped_column(String(24), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at_utc: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, default=utc_now)
    updated_at_utc: Mapped[datetime] = mapped_column(
        UTCDateTime, nullable=False, default=utc_now, onupdate=utc_now
    )
    version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default=text("1")
    )
