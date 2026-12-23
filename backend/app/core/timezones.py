from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def utc_now() -> datetime:
    """Return current timezone-aware UTC datetime."""
    return datetime.now(UTC)


def local_today(iana_timezone: str) -> date:
    """Return today's logical date in the given IANA timezone (fallback: Asia/Kolkata/UTC)."""
    try:
        tz = ZoneInfo(iana_timezone.strip())
    except (ZoneInfoNotFoundError, AttributeError):
        try:
            tz = ZoneInfo("Asia/Kolkata")
        except ZoneInfoNotFoundError:
            tz = ZoneInfo("UTC")
    return utc_now().astimezone(tz).date()


def validate_iana_timezone(value: str) -> str:
    """Validate that value is a recognized IANA timezone name."""
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("Timezone must not be empty")
    try:
        ZoneInfo(cleaned)
    except ZoneInfoNotFoundError as exc:
        raise ValueError(f"Unknown IANA timezone: {cleaned}") from exc
    return cleaned
