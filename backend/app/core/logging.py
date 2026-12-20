import logging
import re
from typing import Any

_SENSITIVE_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(r"(?i)\bBearer\s+[A-Za-z0-9\-._~+/]+=*"),
        "Bearer [REDACTED]",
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
            r"(?i)(\b(?:authorization|password|passcode|refresh_token|access_token|"
            r"secret|jwt_secret_key|token_hash)"
            r"['\"]?\s*[:=]\s*['\"]?)([^'\",\s;}\r\n]+)"
        ),
        r"\1[REDACTED]",
    ),
)


class SensitiveDataFilter(logging.Filter):
    """Redact credentials, cookies, and tokens from log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        redacted = redact_sensitive_text(message)
        if redacted != message:
            record.msg = redacted
            record.args = ()
        return True


def redact_sensitive_text(value: str) -> str:
    result = value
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
        "password_hash",
        "passcode",
        "vault_passcode_hash",
        "vault_kdf_salt",
        "token",
        "token_hash",
        "access_token",
        "refresh_token",
        "jwt_secret_key",
    }
)


def safe_log_extra(data: dict[str, Any]) -> dict[str, Any]:
    """Return a copy with sensitive keys, nested dicts, and embedded token strings redacted."""
    sanitized: dict[str, Any] = {}
    for key, value in data.items():
        if key.lower() in _SENSITIVE_KEYS:
            sanitized[key] = "[REDACTED]"
        elif isinstance(value, dict):
            sanitized[key] = safe_log_extra(value)
        elif isinstance(value, str):
            sanitized[key] = redact_sensitive_text(value)
        else:
            sanitized[key] = value
    return sanitized
