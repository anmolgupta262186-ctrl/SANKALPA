from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

from app.core.errors import AppError
from app.core.logging import redact_sensitive_text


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
