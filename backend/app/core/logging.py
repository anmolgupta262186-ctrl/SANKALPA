import logging
import re
import traceback
from typing import Any

_JSON_OBJECT_KEYS: tuple[str, ...] = (
    "values_json",
    "target_config_json",
    "target_snapshot_json",
)

_JSON_OBJECT_KEY_RE = re.compile(
    r"(?i)(['\"]?(?:" + "|".join(_JSON_OBJECT_KEYS) + r")['\"]?\s*[:=]\s*)(?=\{)"
)

_SENSITIVE_VALUE_KEYS: str = (
    r"authorization|password|new_password|current_password|passcode|"
    r"refresh_token|access_token|reset_token|password_reset_token|token|"
    r"secret|jwt_secret_key|token_hash|resend_api_key|api_key|"
    r"notes|condition_label|private_tracker_name|private_tracker_description|"
    r"values_json|target_config_json|target_snapshot_json"
)

_SENSITIVE_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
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
    (
        re.compile(r'(?i)(["\']?(?:set-cookie|cookie|authorization)["\']?\s*[:=]\s*)"[^"\r\n]*"'),
        r'\1"[REDACTED]"',
    ),
    (
        re.compile(r"(?i)(['\"]?(?:set-cookie|cookie|authorization)['\"]?\s*[:=]\s*)'[^'\r\n]*'"),
        r"\1'[REDACTED]'",
    ),
    (
        re.compile(r"(?i)(\bset-cookie\s*:\s*)[^\r\n}'\"]+"),
        r"\1[REDACTED]",
    ),
    (
        re.compile(
            r"(?i)(\b(?:set-cookie|cookie)\s*[:=]\s*)"
            r"(?:[^\s;,\r\n}'\"]+(?:\s*;\s*[^\s;,\r\n}'\"]+)*)"
        ),
        r"\1[REDACTED]",
    ),
    (
        re.compile(r"(?i)(\bsankalpa_refresh['\"]?\s*[:=]\s*['\"]?)([^'\",\s;}\r\n]+)"),
        r"\1[REDACTED]",
    ),
    (
        re.compile(
            r"(?i)(['\"]?(?:"
            + _SENSITIVE_VALUE_KEYS
            + r")['\"]?\s*[:=]\s*)\"(?:\\.|[^\"\\\r\n])*\""
        ),
        r'\1"[REDACTED]"',
    ),
    (
        re.compile(
            r"(?i)(['\"]?(?:" + _SENSITIVE_VALUE_KEYS + r")['\"]?\s*[:=]\s*)'(?:\\.|[^'\\\r\n])*'"
        ),
        r"\1'[REDACTED]'",
    ),
    (
        re.compile(
            r"(?i)(\b(?:" + _SENSITIVE_VALUE_KEYS + r")['\"]?\s*[:=]\s*['\"]?)([^&'\",\s;}\r\n]+)"
        ),
        r"\1[REDACTED]",
    ),
)


def _redact_json_object_fields(value: str) -> str:
    """Scrub JSON/dict literal objects assigned to sensitive JSON keys."""
    if "{" not in value:
        return value
    parts: list[str] = []
    pos = 0
    while pos < len(value):
        match = _JSON_OBJECT_KEY_RE.search(value, pos)
        if match is None:
            parts.append(value[pos:])
            break
        parts.append(value[pos : match.end()])
        brace_start = match.end()
        depth = 0
        in_quote: str | None = None
        escaped = False
        end_idx = len(value)
        for idx in range(brace_start, len(value)):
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
                    end_idx = idx + 1
                    break
        parts.append("[REDACTED]")
        pos = end_idx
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
        return True


def redact_sensitive_text(value: str) -> str:
    result = _redact_json_object_fields(value)
    for pattern, replacement in _SENSITIVE_PATTERNS:
        result = pattern.sub(replacement, result)
    return result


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
    }
)


def _sanitize_value(value: Any) -> Any:
    if isinstance(value, dict):
        return safe_log_extra(value)
    if isinstance(value, list):
        return [_sanitize_value(item) for item in value]
    if isinstance(value, tuple):
        return tuple(_sanitize_value(item) for item in value)
    if isinstance(value, str):
        return redact_sensitive_text(value)
    return value


def safe_log_extra(data: dict[str, Any]) -> dict[str, Any]:
    """Return a copy with sensitive keys, nested structures, and token strings redacted."""
    is_private_tracker = str(data.get("visibility", "")).lower() == "private"
    sanitized: dict[str, Any] = {}
    for key, value in data.items():
        lower_key = key.lower()
        if lower_key in _SENSITIVE_KEYS or (
            is_private_tracker and lower_key in _PRIVATE_TRACKER_SENSITIVE_KEYS
        ):
            sanitized[key] = "[REDACTED]"
        else:
            sanitized[key] = _sanitize_value(value)
    return sanitized
