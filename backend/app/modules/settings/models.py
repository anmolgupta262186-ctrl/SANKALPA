import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    ForeignKey,
    Integer,
    LargeBinary,
    Numeric,
    String,
    Uuid,
    text,
    true,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.timezones import utc_now
from app.models.base import Base, UTCDateTime


class UserSettings(Base):
    """Per-user preferences, editable targets, and vault metadata (DATABASE.md §3.1 #2)."""

    __tablename__ = "user_settings"
    __table_args__ = (
        CheckConstraint("week_start_day BETWEEN 0 AND 6", name="week_start_day"),
        CheckConstraint(
            "scoring_missing_policy IN ('normalize_active','neutral_baseline','zero_unlogged')",
            name="missing_policy",
        ),
        CheckConstraint(
            "scoring_min_coverage_pct >= 0 AND scoring_min_coverage_pct <= 100",
            name="min_coverage_pct",
        ),
        CheckConstraint(
            "vault_autolock_seconds BETWEEN 30 AND 3600",
            name="vault_autolock",
        ),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="Asia/Kolkata")
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="INR")
    week_start_day: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    targets_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    active_formula_version: Mapped[str] = mapped_column(
        String(20), nullable=False, default="v1.0.0"
    )
    scoring_missing_policy: Mapped[str] = mapped_column(
        String(30), nullable=False, default="normalize_active"
    )
    scoring_min_coverage_pct: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        nullable=False,
        default=Decimal("50.00"),
        server_default=text("50.00"),
    )
    gamification_enabled: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=true(),
    )
    hide_private_mode: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    vault_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    vault_passcode_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    vault_kdf_salt: Mapped[bytes | None] = mapped_column(LargeBinary(32), nullable=True)
    vault_autolock_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=300)
    vault_include_restraint_signal: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    updated_at_utc: Mapped[datetime] = mapped_column(
        UTCDateTime, nullable=False, default=utc_now, onupdate=utc_now
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
