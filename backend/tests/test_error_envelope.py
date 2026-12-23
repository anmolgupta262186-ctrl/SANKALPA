import logging

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field, field_validator

from app.core.errors import AppError
from app.core.logging import (
    SensitiveDataFilter,
    redact_sensitive_text,
    safe_log_extra,
    safe_tracker_log_context,
)


class _SamplePayload(BaseModel):
    count: int = Field(..., ge=1, le=10)


class _SensitivePayload(BaseModel):
    notes: str | None = None
    condition_label: str | None = None
    values_json: dict[str, str] | None = None

    @field_validator("notes")
    @classmethod
    def _reject_bad_notes(cls, value: str | None) -> str | None:
        if value is not None:
            raise ValueError(f"bad notes content: {value}")
        return value

    @field_validator("condition_label")
    @classmethod
    def _reject_bad_condition(cls, value: str | None) -> str | None:
        if value is not None:
            raise ValueError(f"invalid condition: {value}")
        return value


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


def test_logging_redacts_m2_sensitive_fields_and_reset_tokens() -> None:
    resend_key = "re_testAbCdEf1234567890"
    reset_tok = "rst_secret_token_value_987654"

    sample = (
        f"resend_api_key={resend_key} "
        f"https://app.example.com/reset-password?token={reset_tok}&next=/login "
        'notes="very private reflection" '
        'condition_label="Screen time under 50m" '
        'values_json={"achieved": true, "nested": {"observed_value": "42"}} '
        'target_config_json={"kind": "threshold_condition", "condition_label": "Private goal"} '
        'target_snapshot_json={"kind": "simple_binary", "operator": "lt"} '
        'private_tracker_name="Secret Habit" '
        'private_tracker_description="Personal details"'
    )
    redacted = redact_sensitive_text(sample)
    for secret in (
        resend_key,
        reset_tok,
        "very private reflection",
        "Screen time under 50m",
        "observed_value",
        "threshold_condition",
        "Private goal",
        "simple_binary",
        "Secret Habit",
        "Personal details",
    ):
        assert secret not in redacted
    assert "next=/login" in redacted
    assert "[REDACTED]" in redacted


def test_sensitive_data_filter_redacts_exception_traceback() -> None:
    resend_key = "re_tracebackKey987654321"
    reset_tok = "tok_exc_secret_123456"
    log_filter = SensitiveDataFilter()
    try:
        raise RuntimeError(
            f'failure resend_api_key={resend_key} notes="secret diary" reset_token={reset_tok}'
        )
    except RuntimeError as exc:
        record = logging.LogRecord(
            name="sankalpa.test",
            level=logging.ERROR,
            pathname=__file__,
            lineno=1,
            msg="Unhandled error",
            args=(),
            exc_info=(type(exc), exc, exc.__traceback__),
        )

    assert log_filter.filter(record) is True
    assert record.exc_info is None
    assert record.exc_text is not None
    assert resend_key not in record.exc_text
    assert reset_tok not in record.exc_text
    assert "secret diary" not in record.exc_text
    assert "[REDACTED]" in record.exc_text


def test_safe_log_extra_redacts_private_tracker_and_nested_lists() -> None:
    extra = safe_log_extra(
        {
            "visibility": "private",
            "name": "Hidden Tracker Name",
            "description": "Hidden Description",
            "title_override": "Hidden Title",
            "notes": "Sensitive note",
            "condition_label": "Private condition",
            "values_json": {"observed_value": "99"},
            "target_config_json": {"target_value": "50"},
            "target_snapshot_json": {"kind": "threshold_condition"},
            "items": [
                {
                    "visibility": "standard",
                    "name": "Study Hours",
                    "description": "Public tracker",
                    "notes": "Should be hidden",
                },
                "Bearer secret_jwt_token_value",
            ],
            "resend_api_key": "re_extraKey1234567890",
        }
    )
    assert extra["name"] == "[REDACTED]"
    assert extra["description"] == "[REDACTED]"
    assert extra["title_override"] == "[REDACTED]"
    assert extra["notes"] == "[REDACTED]"
    assert extra["condition_label"] == "[REDACTED]"
    assert extra["values_json"] == "[REDACTED]"
    assert extra["target_config_json"] == "[REDACTED]"
    assert extra["target_snapshot_json"] == "[REDACTED]"
    assert extra["resend_api_key"] == "[REDACTED]"
    assert extra["items"][0]["name"] == "Study Hours"
    assert extra["items"][0]["description"] == "Public tracker"
    assert extra["items"][0]["notes"] == "[REDACTED]"
    assert "secret_jwt_token_value" not in extra["items"][1]


def test_validation_and_app_errors_do_not_echo_sensitive_inputs(
    app: FastAPI, client: TestClient
) -> None:
    @app.post("/api/v1/_test/sensitive-validate")
    def _sensitive_validate(payload: _SensitivePayload) -> dict[str, bool]:
        return {"ok": payload is not None}

    resp = client.post(
        "/api/v1/_test/sensitive-validate",
        json={
            "notes": "ultra_private_diary_text",
            "condition_label": "private_threshold_label",
            "values_json": {"bad": 123},
        },
    )
    assert resp.status_code == 422
    assert "ultra_private_diary_text" not in resp.text
    assert "private_threshold_label" not in resp.text
    assert "123" not in resp.text
    assert resp.json()["error"]["code"] == "VALIDATION_ERROR"

    @app.get("/api/v1/_test/sensitive-app-error")
    def _sensitive_app_error() -> None:
        raise AppError(
            status_code=400,
            code="BAD_REQUEST",
            message="Failed with resend_api_key=re_leakTest1234567890",
            details={
                "notes": "do not expose",
                "condition_label": "hidden condition",
                "target_snapshot_json": {"kind": "simple_binary"},
            },
        )

    app_err_resp = client.get("/api/v1/_test/sensitive-app-error")
    assert app_err_resp.status_code == 400
    assert "re_leakTest1234567890" not in app_err_resp.text
    assert "do not expose" not in app_err_resp.text
    assert "hidden condition" not in app_err_resp.text
    assert "simple_binary" not in app_err_resp.text


def test_logging_preserves_color_token_fields_and_redacts_real_tokens() -> None:
    sample = (
        'color_token="indigo" '
        '"color_token": "emerald", '
        "status_color_token=#10b981 "
        '"status_color_token": "#10b981", '
        'color_token_snapshot="#f59e0b" '
        "token=real_secret_token_abc "
        '"token": "quoted_secret_token_xyz" '
        "reset_token=rst_123456 "
        "access_token=acc_987654"
    )
    redacted = redact_sensitive_text(sample)
    assert 'color_token="indigo"' in redacted
    assert '"color_token": "emerald"' in redacted
    assert "status_color_token=#10b981" in redacted
    assert '"status_color_token": "#10b981"' in redacted
    assert 'color_token_snapshot="#f59e0b"' in redacted
    assert "real_secret_token_abc" not in redacted
    assert "quoted_secret_token_xyz" not in redacted
    assert "rst_123456" not in redacted
    assert "acc_987654" not in redacted


def test_logging_redacts_multiline_and_unclosed_quoted_sensitive_values() -> None:
    multiline_double = 'notes="line 1\nline 2\nsecret_line_3" status_color_token=#10b981'
    r1 = redact_sensitive_text(multiline_double)
    assert "line 1" not in r1
    assert "secret_line_3" not in r1
    assert 'notes="[REDACTED]"' in r1
    assert "status_color_token=#10b981" in r1

    multiline_single = "notes='a\r\nb\\'c\nd_secret' color_token=indigo"
    r2 = redact_sensitive_text(multiline_single)
    assert "d_secret" not in r2
    assert "notes='[REDACTED]'" in r2
    assert "color_token=indigo" in r2

    json_multiline = '{"condition_label": "line1\nline2_secret", "color_token": "indigo"}'
    r3 = redact_sensitive_text(json_multiline)
    assert "line1" not in r3
    assert "line2_secret" not in r3
    assert '"color_token": "indigo"' in r3

    unclosed = 'notes="secret1\nsecret2_truncated'
    r4 = redact_sensitive_text(unclosed)
    assert "secret1" not in r4
    assert "secret2_truncated" not in r4
    assert "[REDACTED]" in r4


def test_validation_error_short_inputs_do_not_corrupt_messages(
    app: FastAPI, client: TestClient
) -> None:
    class _ShortInputPayload(BaseModel):
        count: int
        password: str = Field(..., min_length=10)
        notes: str = Field(..., min_length=5)

    @app.post("/api/v1/_test/short-validate")
    def _short_validate(payload: _ShortInputPayload) -> dict[str, int]:
        return {"count": payload.count}

    resp = client.post(
        "/api/v1/_test/short-validate",
        json={"count": "in", "password": "a", "notes": "in"},
    )
    assert resp.status_code == 422
    issues = {i["field"]: i["message"] for i in resp.json()["error"]["details"]["issues"]}
    assert (
        issues["count"] == "Input should be a valid integer, unable to parse string as an integer"
    )
    assert issues["password"] == "String should have at least 10 characters"
    assert issues["notes"] == "String should have at least 5 characters"
    assert "[REDACTED]" not in issues["count"]
    assert "[REDACTED]" not in issues["password"]
    assert "[REDACTED]" not in issues["notes"]


def test_sensitive_literal_error_does_not_leak_input(app: FastAPI, client: TestClient) -> None:
    from typing import Literal

    class _SensitiveEnumPayload(BaseModel):
        notes: Literal["safe_a", "safe_b"]

    @app.post("/api/v1/_test/sensitive-enum")
    def _sensitive_enum(payload: _SensitiveEnumPayload) -> dict[str, str]:
        return {"ok": payload.notes}

    resp = client.post("/api/v1/_test/sensitive-enum", json={"notes": "ultra_secret_literal_val"})
    assert resp.status_code == 422
    assert "ultra_secret_literal_val" not in resp.text
    assert resp.json()["error"]["details"]["issues"][0]["message"] == "Invalid value"


def test_safe_tracker_log_context_and_filter_extra_scrubbing() -> None:
    class _FakeTracker:
        def __init__(self, visibility: str | None, name: str) -> None:
            self.id = "trk-123"
            self.visibility = visibility
            self.tracking_mode = "yes_no"
            self.entry_mode = "multi_entry"
            self.name = name

    priv = safe_tracker_log_context(
        _FakeTracker("private", "Secret Habit"),
        name="Secret Habit",
        description="Should hide",
        nested={"label": "Nested Secret", "color_token": "indigo"},
        color_token="indigo",
    )
    assert priv["visibility"] == "private"
    assert priv["name"] == "[REDACTED]"
    assert priv["description"] == "[REDACTED]"
    assert priv["nested"]["label"] == "[REDACTED]"
    assert priv["nested"]["color_token"] == "indigo"
    assert priv["color_token"] == "indigo"

    unknown = safe_tracker_log_context(
        _FakeTracker(None, "Unknown Visibility"),
        name="Unknown Visibility",
    )
    assert unknown["visibility"] == "private"
    assert unknown["name"] == "[REDACTED]"

    std = safe_tracker_log_context(
        _FakeTracker("standard", "Study"),
        name="Study",
        color_token="emerald",
    )
    assert std["visibility"] == "standard"
    assert std["name"] == "Study"
    assert std["color_token"] == "emerald"

    # SensitiveDataFilter scrubs extra attributes on LogRecord
    log_filter = SensitiveDataFilter()
    record = logging.LogRecord(
        name="sankalpa.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Tracker updated",
        args=(),
        exc_info=None,
    )
    record.visibility = "private"
    record.name_override = "ok"
    record.tracker_name = "Hidden Tracker"
    record.notes = "My private diary"
    record.color_token = "indigo"
    assert log_filter.filter(record) is True
    assert record.__dict__["tracker_name"] == "[REDACTED]"
    assert record.__dict__["notes"] == "[REDACTED]"
    assert record.__dict__["color_token"] == "indigo"
