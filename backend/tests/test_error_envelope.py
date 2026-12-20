import logging

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

from app.core.errors import AppError
from app.core.logging import SensitiveDataFilter, redact_sensitive_text, safe_log_extra


class _SamplePayload(BaseModel):
    count: int = Field(..., ge=1, le=10)


def test_not_found_returns_standard_error_envelope(client: TestClient) -> None:
    response = client.get("/api/v1/does-not-exist", headers={"X-Request-ID": "req_custom_123"})
    assert response.status_code == 404
    assert response.headers["X-Request-ID"] == "req_custom_123"

    body = response.json()
    assert body["error"]["code"] == "NOT_FOUND"
    assert body["error"]["request_id"] == "req_custom_123"
    assert isinstance(body["error"]["message"], str)
    assert isinstance(body["error"]["details"], dict)


def test_validation_error_returns_standard_envelope(app: FastAPI, client: TestClient) -> None:
    @app.post("/api/v1/_test/validate")
    def _validate(payload: _SamplePayload) -> dict[str, int]:
        return {"count": payload.count}

    response = client.post("/api/v1/_test/validate", json={"count": 99})
    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert "count" in body["error"]["message"]
    assert len(body["error"]["details"]["issues"]) == 1
    assert body["error"]["request_id"] == response.headers["X-Request-ID"]


def test_app_error_returns_standard_envelope(app: FastAPI, client: TestClient) -> None:
    @app.get("/api/v1/_test/app-error")
    def _app_error() -> None:
        raise AppError(
            status_code=409,
            code="VERSION_CONFLICT",
            message="Resource version is stale",
            details={"expected": 2, "actual": 1},
        )

    response = client.get("/api/v1/_test/app-error")
    assert response.status_code == 409
    body = response.json()
    assert body["error"]["code"] == "VERSION_CONFLICT"
    assert body["error"]["details"] == {"expected": 2, "actual": 1}


def test_unhandled_exception_hides_traceback(app: FastAPI, client: TestClient) -> None:
    @app.get("/api/v1/_test/boom")
    def _boom() -> None:
        raise RuntimeError("sensitive internal detail should never leak")

    response = client.get("/api/v1/_test/boom")
    assert response.status_code == 500
    body = response.json()
    assert body["error"]["code"] == "INTERNAL_SERVER_ERROR"
    assert "sensitive internal detail" not in response.text
    assert "Traceback" not in response.text


def test_logging_redacts_secrets() -> None:
    sample = "Authorization: Bearer eyJhbGciOiJIUzI1NiJ9 password=supersecret cookie=abc123"
    redacted = redact_sensitive_text(sample)
    assert "eyJhbGciOiJIUzI1NiJ9" not in redacted
    assert "supersecret" not in redacted
    assert "abc123" not in redacted
    assert "[REDACTED]" in redacted


def test_logging_redacts_cookies_set_cookie_and_refresh_tokens() -> None:
    raw_token = "tok_refresh_secret_9876543210abcdef"

    # Standalone sankalpa_refresh value
    standalone = redact_sensitive_text(f"sankalpa_refresh={raw_token} ok=true")
    assert raw_token not in standalone
    assert "ok=true" in standalone

    # Multi-cookie header string preserving trailing non-cookie fields
    multi_cookie = redact_sensitive_text(
        f"Cookie: theme=dark; sankalpa_refresh={raw_token}; other=1 status=401"
    )
    assert raw_token not in multi_cookie
    assert "theme=dark" not in multi_cookie
    assert "other=1" not in multi_cookie
    assert "status=401" in multi_cookie

    # Set-Cookie header including Expires comma and attributes
    set_cookie = redact_sensitive_text(
        f"Set-Cookie: sankalpa_refresh={raw_token}; Expires=Wed, 21 Oct 2026 07:28:00 GMT; "
        "Max-Age=1209600; Path=/api/v1/auth; HttpOnly; SameSite=lax"
    )
    assert raw_token not in set_cookie
    assert "Max-Age" not in set_cookie
    assert "[REDACTED]" in set_cookie

    # Dict / JSON representations with quoted headers
    json_line = (
        f'{{"Cookie": "a=1; sankalpa_refresh={raw_token}", '
        f'"Set-Cookie": "sankalpa_refresh={raw_token}; HttpOnly", '
        f'"sankalpa_refresh": "{raw_token}"}}'
    )
    redacted_json = redact_sensitive_text(json_line)
    assert raw_token not in redacted_json
    assert "a=1" not in redacted_json
    assert "HttpOnly" not in redacted_json

    # SensitiveDataFilter on a real LogRecord with %s arguments
    log_filter = SensitiveDataFilter()
    record = logging.LogRecord(
        name="sankalpa.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Cookie: pref=1; sankalpa_refresh=%s status=%d",
        args=(raw_token, 401),
        exc_info=None,
    )
    assert log_filter.filter(record) is True
    rendered = record.getMessage()
    assert raw_token not in rendered
    assert "pref=1" not in rendered
    assert "status=401" in rendered

    # safe_log_extra redacts sensitive keys, nested dicts, and embedded cookie strings
    extra = safe_log_extra(
        {
            "sankalpa_refresh": raw_token,
            "Cookie": f"a=1; sankalpa_refresh={raw_token}",
            "Set-Cookie": f"sankalpa_refresh={raw_token}; HttpOnly",
            "headers": {
                "Authorization": "Bearer secret-jwt",
                "Cookie": f"sankalpa_refresh={raw_token}",
                "X-Request-ID": "req_123",
            },
            "note": f"got sankalpa_refresh={raw_token}",
            "count": 3,
        }
    )
    assert extra["sankalpa_refresh"] == "[REDACTED]"
    assert extra["Cookie"] == "[REDACTED]"
    assert extra["Set-Cookie"] == "[REDACTED]"
    assert extra["headers"]["Authorization"] == "[REDACTED]"
    assert extra["headers"]["Cookie"] == "[REDACTED]"
    assert extra["headers"]["X-Request-ID"] == "req_123"
    assert raw_token not in extra["note"]
    assert extra["count"] == 3
