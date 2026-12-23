import logging
import re
import traceback
from collections.abc import Mapping
from typing import Any

_JSON_OBJECT_KEYS: frozenset[str] = frozenset(
    {
        "values_json",
        "target_config_json",
        "target_snapshot_json",
    }
)

_ALL_SENSITIVE_VALUE_KEYS: tuple[str, ...] = (
    "password_reset_token",
    "private_tracker_description",
    "private_tracker_name",
    "target_snapshot_json",
    "target_config_json",
    "current_password",
    "missed_targets_json",
    "freeform_markdown",
    "vault_passcode_hash",
    "sankalpa_refresh",
    "condition_label",
    "next_focus_text",
    "friction_text",
    "wins_text",
    "jwt_secret_key",
    "resend_api_key",
    "vault_kdf_salt",
    "authorization",
    "refresh_token",
    "password_hash",
    "new_password",
    "access_token",
    "values_json",
    "reset_token",
    "token_hash",
    "set-cookie",
    "passcode",
    "password",
    "api_key",
    "cookie",
    "secret",
    "notes",
    "token",
)

_KEYS_ALT = "|".join(re.escape(k) for k in _ALL_SENSITIVE_VALUE_KEYS)

# Exact key-boundary matcher:
# - Quoted key: opening & closing quote must wrap the exact key name
# - Unquoted key: must not be preceded by [A-Za-z0-9_'-] (so color_token /
#   status_color_token / color_token_snapshot never match `token`)
_SENSITIVE_KEY_ASSIGN_RE = re.compile(
    rf"(?i)(?:"
    rf"(?P<kq>['\"])(?P<qkey>{_KEYS_ALT})(?P=kq)\s*[:=]\s*"
    rf"|"
    rf"(?<![A-Za-z0-9_'\-])(?P<ukey>{_KEYS_ALT})\s*[:=]\s*"
    rf")"
)

_HEADER_SET_COOKIE_KEYS: frozenset[str] = frozenset({"set-cookie"})
_HEADER_COOKIE_KEYS: frozenset[str] = frozenset({"cookie"})

_PRE_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(r"(?i)\bBearer\s+[A-Za-z0-9\-._~+/]+=*"),
        "Bearer [REDACTED]",
    ),
    (
        re.compile(r"\bre_[A-Za-z0-9_]{8,}\b"),
        "[REDACTED]",
    ),
    (
        re.compile(r"(?i)([?&](?:token|reset_token)=)[^&\s\"'<>]+"),
        r"\1[REDACTED]",
    ),
)

_STANDARD_LOG_RECORD_ATTRS: frozenset[str] = frozenset(
    {
        "args",
        "asctime",
        "created",
        "exc_info",
        "exc_text",
        "filename",
        "funcName",
        "levelname",
        "levelno",
        "lineno",
        "module",
        "msecs",
        "message",
        "msg",
        "name",
        "pathname",
        "process",
        "processName",
        "relativeCreated",
        "stack_info",
        "taskName",
        "thread",
        "threadName",
    }
)


def _scan_json_object_end(value: str, start: int) -> int:
    """Return index just past the closing brace matching value[start] == '{'."""
    depth = 0
    in_quote: str | None = None
    escaped = False
    for idx in range(start, len(value)):
        ch = value[idx]
        if in_quote is not None:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == in_quote:
                in_quote = None
            continue
        if ch in ("'", '"'):
            in_quote = ch
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return idx + 1
    return len(value)


def _scan_quoted_end(value: str, start: int, quote: str) -> tuple[int, bool]:
    """Scan across newlines honoring backslash escapes. Returns (end_idx, closed)."""
    escaped = False
    for idx in range(start + 1, len(value)):
        ch = value[idx]
        if escaped:
            escaped = False
        elif ch == "\\":
            escaped = True
        elif ch == quote:
            return idx + 1, True
    return len(value), False


def _scan_unquoted_end(value: str, start: int, key_lower: str) -> int:
    if key_lower in _HEADER_SET_COOKIE_KEYS:
        m = re.match(r"[^\r\n}'\"]+", value[start:])
        return start + m.end() if m else start
    if key_lower in _HEADER_COOKIE_KEYS:
        m = re.match(
            r"(?:[^\s;,\r\n}'\"]+(?:\s*;\s*[^\s;,\r\n}'\"]+)*)",
            value[start:],
        )
        return start + m.end() if m else start
    m = re.match(r"[^&'\",\s;}\r\n]+", value[start:])
    return start + m.end() if m else start


def _redact_sensitive_key_values(value: str) -> str:
    """Scan text for exact sensitive key assignments and redact values safely."""
    parts: list[str] = []
    pos = 0
    length = len(value)
    while pos < length:
        match = _SENSITIVE_KEY_ASSIGN_RE.search(value, pos)
        if match is None:
            parts.append(value[pos:])
            break
        key_name = (match.group("qkey") or match.group("ukey") or "").lower()
        val_start = match.end()
        parts.append(value[pos:val_start])
        if val_start >= length:
            pos = val_start
            break
        first = value[val_start]
        if first == "{":
            end_idx = _scan_json_object_end(value, val_start)
            parts.append("[REDACTED]")
            pos = end_idx
        elif first in ("'", '"'):
            end_idx, closed = _scan_quoted_end(value, val_start, first)
            if closed:
                parts.append(f"{first}[REDACTED]{first}")
            else:
                parts.append(f"{first}[REDACTED]")
            pos = end_idx
        else:
            end_idx = _scan_unquoted_end(value, val_start, key_name)
            if end_idx > val_start:
                parts.append("[REDACTED]")
                pos = end_idx
            else:
                pos = val_start
    return "".join(parts)


class SensitiveDataFilter(logging.Filter):
    """Redact credentials, cookies, tokens, and private tracker payloads from log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        redacted = redact_sensitive_text(message)
        if redacted != message:
            record.msg = redacted
            record.args = ()
        if record.exc_text:
            record.exc_text = redact_sensitive_text(record.exc_text)
        elif record.exc_info and isinstance(record.exc_info, tuple):
            formatted = "".join(traceback.format_exception(*record.exc_info))
            record.exc_text = redact_sensitive_text(formatted)
            record.exc_info = None

        extra_keys = [k for k in record.__dict__ if k not in _STANDARD_LOG_RECORD_ATTRS]
        if extra_keys:
            raw_extras = {k: record.__dict__[k] for k in extra_keys}
            sanitized_extras = safe_log_extra(raw_extras)
            for k, v in sanitized_extras.items():
                record.__dict__[k] = v
        return True


def redact_sensitive_text(value: str) -> str:
    result = value
    for pattern, replacement in _PRE_PATTERNS:
        result = pattern.sub(replacement, result)
    return _redact_sensitive_key_values(result)


def configure_logging(level: str = "INFO") -> None:
    """Configure concise structured logging with credential redaction."""
    root = logging.getLogger()
    root.setLevel(getattr(logging, level.upper(), logging.INFO))

    if not any(isinstance(f, SensitiveDataFilter) for f in root.filters):
        root.addFilter(SensitiveDataFilter())

    if not root.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
        handler.addFilter(SensitiveDataFilter())
        root.addHandler(handler)
    else:
        for existing_handler in root.handlers:
            if not any(isinstance(f, SensitiveDataFilter) for f in existing_handler.filters):
                existing_handler.addFilter(SensitiveDataFilter())


_SENSITIVE_KEYS: frozenset[str] = frozenset(
    {
        "authorization",
        "cookie",
        "set-cookie",
        "sankalpa_refresh",
        "password",
        "new_password",
        "current_password",
        "password_hash",
        "passcode",
        "vault_passcode_hash",
        "vault_kdf_salt",
        "token",
        "token_hash",
        "reset_token",
        "password_reset_token",
        "access_token",
        "refresh_token",
        "jwt_secret_key",
        "resend_api_key",
        "api_key",
        "secret",
        "notes",
        "values_json",
        "target_config_json",
        "target_snapshot_json",
        "condition_label",
        "private_tracker_name",
        "private_tracker_description",
    }
)

_PRIVATE_TRACKER_SENSITIVE_KEYS: frozenset[str] = frozenset(
    {
        "name",
        "description",
        "title_override",
        "label",
        "title",
        "tracker_name",
        "tracker_name_snapshot",
        "status_label_snapshot",
    }
)


def _sanitize_value(value: Any, *, is_private: bool) -> Any:
    if isinstance(value, Mapping):
        return safe_log_extra(value, is_private=is_private)
    if isinstance(value, list):
        return [_sanitize_value(item, is_private=is_private) for item in value]
    if isinstance(value, tuple):
        return tuple(_sanitize_value(item, is_private=is_private) for item in value)
    if isinstance(value, str):
        return redact_sensitive_text(value)
    return value


def safe_log_extra(data: Mapping[str, Any], *, is_private: bool = False) -> dict[str, Any]:
    """Return a copy with sensitive keys, nested structures, and token strings redacted."""
    if "visibility" in data:
        effective_private = str(data.get("visibility", "")).lower() == "private"
    else:
        effective_private = is_private or (data.get("is_private") is True)
    sanitized: dict[str, Any] = {}
    for key, value in data.items():
        lower_key = str(key).lower()
        if lower_key in _SENSITIVE_KEYS or (
            effective_private and lower_key in _PRIVATE_TRACKER_SENSITIVE_KEYS
        ):
            sanitized[key] = "[REDACTED]"
        else:
            sanitized[key] = _sanitize_value(value, is_private=effective_private)
    return sanitized


def safe_tracker_log_context(tracker: Any, **extra: Any) -> dict[str, Any]:
    """Build a standardized, privacy-safe log context dict for any tracker object or mapping.

    Defaults conservatively to private visibility when visibility is missing or unknown so
    future callers cannot accidentally leak private tracker metadata into logs.
    """
    if isinstance(tracker, Mapping):
        raw_visibility = tracker.get("visibility")
        tracker_id = tracker.get("id") or tracker.get("tracker_id")
        tracking_mode = tracker.get("tracking_mode")
        entry_mode = tracker.get("entry_mode")
    else:
        raw_visibility = getattr(tracker, "visibility", None)
        tracker_id = getattr(tracker, "id", None)
        tracking_mode = getattr(tracker, "tracking_mode", None)
        entry_mode = getattr(tracker, "entry_mode", None)

    visibility = str(raw_visibility).lower() if raw_visibility is not None else "private"
    if visibility not in ("standard", "private"):
        visibility = "private"
    is_private = visibility == "private"

    payload: dict[str, Any] = {
        "tracker_id": str(tracker_id) if tracker_id is not None else None,
        "visibility": visibility,
    }
    if tracking_mode is not None:
        payload["tracking_mode"] = str(tracking_mode)
    if entry_mode is not None:
        payload["entry_mode"] = str(entry_mode)
    payload.update(extra)
    return safe_log_extra(payload, is_private=is_private)
