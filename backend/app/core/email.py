"""Optional email delivery abstraction for password recovery (ARD-13 / Q2)."""

from dataclasses import dataclass
from typing import Protocol

import httpx

from app.core.config import Settings

RESEND_API_URL = "https://api.resend.com/emails"
_DEFAULT_TIMEOUT_SECONDS = 10.0


class EmailDeliveryError(Exception):
    """Sanitized email delivery failure — never contains API keys or reset tokens."""


@dataclass(frozen=True)
class EmailMessage:
    to: str
    subject: str
    text: str
    html: str | None = None


class EmailProvider(Protocol):
    def send(self, message: EmailMessage) -> None: ...


class ResendEmailProvider:
    """Lightweight HTTPS client for Resend REST API using httpx (Q2)."""

    def __init__(
        self,
        *,
        api_key: str,
        from_email: str,
        timeout_seconds: float = _DEFAULT_TIMEOUT_SECONDS,
        http_client: httpx.Client | None = None,
    ) -> None:
        self._api_key = api_key
        self._from_email = from_email
        self._timeout_seconds = timeout_seconds
        self._http_client = http_client

    def send(self, message: EmailMessage) -> None:
        payload: dict[str, object] = {
            "from": self._from_email,
            "to": [message.to],
            "subject": message.subject,
            "text": message.text,
        }
        if message.html is not None:
            payload["html"] = message.html
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        try:
            if self._http_client is not None:
                response = self._http_client.post(
                    RESEND_API_URL,
                    json=payload,
                    headers=headers,
                    timeout=self._timeout_seconds,
                )
            else:
                with httpx.Client(timeout=self._timeout_seconds) as client:
                    response = client.post(
                        RESEND_API_URL,
                        json=payload,
                        headers=headers,
                    )
        except httpx.HTTPError as exc:
            raise EmailDeliveryError(
                f"Email provider transport failure ({type(exc).__name__})."
            ) from None

        if response.status_code >= 400:
            raise EmailDeliveryError(
                f"Email provider rejected request (status={response.status_code})."
            )


def build_email_provider(settings: Settings) -> EmailProvider | None:
    """Construct configured EmailProvider or None when optional recovery is disabled."""
    if not settings.email_recovery_enabled:
        return None
    if settings.email_provider == "resend":
        if settings.resend_api_key is None or not settings.resend_from_email:
            return None
        return ResendEmailProvider(
            api_key=settings.resend_api_key.get_secret_value(),
            from_email=settings.resend_from_email.strip(),
        )
    return None
