import re
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.timezones import validate_iana_timezone
from app.modules.settings.schemas import ScoringTargets

_ISO_CURRENCY_RE = re.compile(r"^[A-Z]{3}$")


class SetupStatusResponse(BaseModel):
    initialized: bool


class SetupRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    display_name: str = Field(..., min_length=1, max_length=120)
    password: str = Field(..., min_length=10, max_length=128)
    timezone: str = "Asia/Kolkata"
    currency: str = "INR"
    week_start_day: int = Field(default=1, ge=0, le=6)
    targets_json: ScoringTargets | None = None

    @field_validator("display_name")
    @classmethod
    def check_display_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("display_name must not be blank")
        return cleaned

    @field_validator("timezone")
    @classmethod
    def check_timezone(cls, value: str) -> str:
        return validate_iana_timezone(value)

    @field_validator("currency")
    @classmethod
    def check_currency(cls, value: str) -> str:
        upper = value.strip().upper()
        if not _ISO_CURRENCY_RE.match(upper):
            raise ValueError("currency must be a 3-letter ISO-4217 code")
        return upper


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class UserPublic(BaseModel):
    """Public user DTO — explicitly excludes password_hash."""

    id: uuid.UUID
    email: str
    display_name: str
    role: str
    is_active: bool
    last_login_at_utc: datetime | None
    created_at_utc: datetime


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserPublic


class RecoveryStatusResponse(BaseModel):
    """Global non-sensitive status indicating whether optional email recovery is enabled."""

    email_recovery_enabled: bool


class ForgotPasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr


class ForgotPasswordResponse(BaseModel):
    message: str


class ResetPasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: str = Field(..., min_length=16, max_length=256)
    new_password: str = Field(..., min_length=10, max_length=128)


class ResetPasswordResponse(BaseModel):
    message: str


class ChangePasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=10, max_length=128)


class ChangePasswordResponse(AuthTokenResponse):
    revoked_other_sessions: int


class SessionPublic(BaseModel):
    """Active session DTO — explicitly excludes token_hash."""

    id: uuid.UUID
    is_current: bool
    user_agent: str | None
    ip_address: str | None
    created_at_utc: datetime
    last_used_at_utc: datetime
    expires_at_utc: datetime


class RevokeOtherSessionsResponse(BaseModel):
    revoked_count: int


class DeleteAccountRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_password: str = Field(..., min_length=1, max_length=128)
    confirm_email: str = Field(..., min_length=1, max_length=255)
    confirm_phrase: str = Field(..., min_length=1, max_length=64)
