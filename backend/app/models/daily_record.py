import uuid
from datetime import date, datetime

from sqlalchemy import Boolean, Date, ForeignKey, Index, Integer, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.timezones import utc_now
from app.models.base import Base, UTCDateTime


class DailyRecord(Base):
    """Daily anchor table for day-level flags (DATABASE.md §3.1 #3)."""

    __tablename__ = "daily_records"
    __table_args__ = (
        UniqueConstraint("user_id", "record_date", name="uq_daily_records_user_date"),
        Index("idx_daily_records_user_date", "user_id", "record_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    record_date: Mapped[date] = mapped_column(Date, nullable=False)
    day_timezone: Mapped[str] = mapped_column(String(64), nullable=False)
    is_rest_day: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_sick_or_travel_day: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    zero_spend_confirmed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    day_plan_created_at_utc: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    created_at_utc: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, default=utc_now)
    updated_at_utc: Mapped[datetime] = mapped_column(
        UTCDateTime, nullable=False, default=utc_now, onupdate=utc_now
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
