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
    true,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.timezones import utc_now
from app.models.base import Base, UTCDateTime


class Tracker(Base):
    """Custom tracker definitions across workspaces or standalone (DATABASE.md §3.2 #8)."""

    __tablename__ = "trackers"
    __table_args__ = (
        CheckConstraint("entry_mode IN ('single_daily','multi_entry')", name="entry_mode"),
        CheckConstraint("tracking_mode IN ('manual_input','yes_no')", name="tracking_mode"),
        CheckConstraint("visibility IN ('standard','private')", name="visibility"),
        CheckConstraint("scoring_weight >= 0", name="scoring_weight"),
        CheckConstraint(
            "scoring_rule_type IS NULL OR scoring_rule_type IN "
            "('binary','threshold_linear','cap_decay','target_band','scale_linear',"
            "'checklist_ratio','range_tiers','composite_weighted')",
            name="scoring_rule_type",
        ),
        Index("idx_trackers_user_ws", "user_id", "workspace_id", "is_archived", "sort_order"),
        Index("idx_trackers_user_scoring", "user_id", "scoring_enabled", "is_archived"),
        Index("idx_trackers_user_vis", "user_id", "visibility", "is_archived"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    workspace_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("workspaces.id", ondelete="SET NULL"), nullable=True
    )
    category_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("tracker_categories.id", ondelete="SET NULL"), nullable=True
    )
    template_key: Mapped[str | None] = mapped_column(String(64), nullable=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(String(400), nullable=True)
    icon: Mapped[str] = mapped_column(
        String(40), nullable=False, default="activity", server_default=text("'activity'")
    )
    color_token: Mapped[str] = mapped_column(
        String(24), nullable=False, default="indigo", server_default=text("'indigo'")
    )
    entry_mode: Mapped[str] = mapped_column(String(20), nullable=False)
    tracking_mode: Mapped[str] = mapped_column(
        String(20), nullable=False, default="manual_input", server_default=text("'manual_input'")
    )
    target_config_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    schedule_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    status_config_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    show_in_calendar: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=true()
    )
    visibility: Mapped[str] = mapped_column(
        String(20), nullable=False, default="standard", server_default=text("'standard'")
    )
    rating_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
    )
    rating_config_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    scoring_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
    )
    scoring_weight: Mapped[Decimal] = mapped_column(
        Numeric(6, 2),
        nullable=False,
        default=Decimal("10.00"),
        server_default=text("10.00"),
    )
    scoring_rule_type: Mapped[str | None] = mapped_column(String(30), nullable=True)
    scoring_config_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    connector_key: Mapped[str | None] = mapped_column(String(40), nullable=True)
    sort_order: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    is_archived: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
    )
    archived_at_utc: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    created_at_utc: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, default=utc_now)
    updated_at_utc: Mapped[datetime] = mapped_column(
        UTCDateTime, nullable=False, default=utc_now, onupdate=utc_now
    )
    version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default=text("1")
    )


class TrackerField(Base):
    """Relational field definitions governing runtime payload validation (DATABASE.md §3.2 #9)."""

    __tablename__ = "tracker_fields"
    __table_args__ = (
        CheckConstraint(
            "field_type IN ('boolean','number','duration','rating','checklist',"
            "'text','select','multi_select','currency','time_of_day')",
            name="field_type",
        ),
        CheckConstraint(
            "aggregation_mode IN ('sum','avg','latest','max','min','count')",
            name="aggregation_mode",
        ),
        UniqueConstraint("tracker_id", "field_key", name="uq_tracker_fields_tracker_key"),
        Index(
            "uq_tracker_fields_primary_metric",
            "tracker_id",
            unique=True,
            sqlite_where=text("is_primary_metric = true AND is_archived = false"),
            postgresql_where=text("is_primary_metric = true AND is_archived = false"),
        ),
        Index("idx_tracker_fields_tracker", "user_id", "tracker_id", "is_archived", "sort_order"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    tracker_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("trackers.id", ondelete="CASCADE"), nullable=False
    )
    field_key: Mapped[str] = mapped_column(String(64), nullable=False)
    label: Mapped[str] = mapped_column(String(80), nullable=False)
    field_type: Mapped[str] = mapped_column(String(20), nullable=False)
    unit: Mapped[str | None] = mapped_column(String(20), nullable=True)
    is_required: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
    )
    is_primary_metric: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
    )
    aggregation_mode: Mapped[str] = mapped_column(
        String(15), nullable=False, default="sum", server_default=text("'sum'")
    )
    default_value_json: Mapped[Any] = mapped_column(JSON, nullable=True)
    validation_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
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


class TrackerEntry(Base):
    """Atomic entry records with validated typed JSON payload (DATABASE.md §3.2 #10)."""

    __tablename__ = "tracker_entries"
    __table_args__ = (
        CheckConstraint(
            "completion_ratio IS NULL OR (completion_ratio >= 0 AND completion_ratio <= 1)",
            name="completion_ratio",
        ),
        CheckConstraint(
            "source IN ('manual','timer','telemetry','import')",
            name="source",
        ),
        Index(
            "uq_tracker_entries_user_client_id",
            "user_id",
            "client_entry_id",
            unique=True,
            sqlite_where=text("client_entry_id IS NOT NULL"),
            postgresql_where=text("client_entry_id IS NOT NULL"),
        ),
        Index(
            "idx_tracker_entries_tracker_date",
            "user_id",
            "tracker_id",
            "record_date",
            "occurred_at_utc",
        ),
        Index("idx_tracker_entries_user_date", "user_id", "record_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    tracker_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("trackers.id", ondelete="CASCADE"), nullable=False
    )
    record_date: Mapped[date] = mapped_column(Date, nullable=False)
    occurred_at_utc: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False)
    values_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    primary_numeric_value: Mapped[Decimal | None] = mapped_column(Numeric(14, 4), nullable=True)
    primary_boolean_value: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    target_snapshot_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    completion_ratio: Mapped[Decimal | None] = mapped_column(Numeric(5, 4), nullable=True)
    computed_status_key: Mapped[str] = mapped_column(
        String(40), nullable=False, default="unlogged", server_default=text("'unlogged'")
    )
    status_override_key: Mapped[str | None] = mapped_column(String(40), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    source: Mapped[str] = mapped_column(
        String(20), nullable=False, default="manual", server_default=text("'manual'")
    )
    client_entry_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at_utc: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, default=utc_now)
    updated_at_utc: Mapped[datetime] = mapped_column(
        UTCDateTime, nullable=False, default=utc_now, onupdate=utc_now
    )
    version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default=text("1")
    )
