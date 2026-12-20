import logging
import re
from typing import Any

_SENSITIVE_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(r"(?i)\bBearer\s+[A-Za-z0-9\-._~+/]+=*"),
        "Bearer [REDACTED]",
    ),
    (
        re.compile(
            r"(?i)(authorization|cookie|set-cookie|password|passcode|refresh_token|access_token|secret)"
            r"(['\"]?\s*[:=]\s*['\"]?)([^'\",\s}]+)"
        ),
        r"\1\2[REDACTED]",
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


def safe_log_extra(data: dict[str, Any]) -> dict[str, Any]:
    """Return a shallow dict copy with sensitive keys redacted."""
    sensitive_keys = {
        "authorization",
        "cookie",
        "set-cookie",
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
    return {k: ("[REDACTED]" if k.lower() in sensitive_keys else v) for k, v in data.items()}
