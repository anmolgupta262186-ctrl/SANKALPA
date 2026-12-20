from datetime import UTC, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def utc_now() -> datetime:
    """Return current timezone-aware UTC datetime."""
    return datetime.now(UTC)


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
