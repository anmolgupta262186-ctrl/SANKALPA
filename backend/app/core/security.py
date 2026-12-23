import hashlib
import secrets
import uuid
from dataclasses import dataclass
from datetime import timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from app.core.config import Settings
from app.core.timezones import utc_now

# OWASP baseline Argon2id parameters (AGENTS.md §6.1)
_PASSWORD_HASHER = PasswordHasher(
    time_cost=2,
    memory_cost=19456,
    parallelism=1,
    hash_len=32,
    salt_len=16,
)

# Precomputed valid Argon2id hash matching _PASSWORD_HASHER parameters for unknown-email
# login timing equalization (SEC-L2). Always discarded; never grants authentication.
_DUMMY_PASSWORD_HASH = (
    "$argon2id$v=19$m=19456,t=2,p=1$b0jm3/0IdMO8tU4Heh8acg$"
    "7BaePbUwzJwKCfy5qcDaOz44w/dfuNfaQqAMMdttiMU"
)


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using OWASP-baseline Argon2id."""
    return _PASSWORD_HASHER.hash(plain_password)


def verify_password(password_hash: str, plain_password: str) -> bool:
    """Constant-time Argon2id password verification."""
    try:
        return _PASSWORD_HASHER.verify(password_hash, plain_password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def verify_dummy_password(plain_password: str) -> None:
    """Run constant-cost Argon2id verification for unknown-email timing protection."""
    verify_password(_DUMMY_PASSWORD_HASH, plain_password)


def needs_password_rehash(password_hash: str) -> bool:
    """Return True if stored Argon2id hash parameters should be upgraded."""
    return _PASSWORD_HASHER.check_needs_rehash(password_hash)


def generate_refresh_token() -> str:
    """Generate a cryptographically random 384-bit opaque refresh token."""
    return secrets.token_urlsafe(48)


def hash_refresh_token(raw_token: str) -> str:
    """Compute SHA-256 hex digest of an opaque refresh token for DB storage."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class AccessTokenClaims:
    user_id: uuid.UUID
    session_id: uuid.UUID
    jti: str


def create_access_token(
    user_id: uuid.UUID,
    session_id: uuid.UUID,
    settings: Settings,
) -> tuple[str, int]:
    """Sign a short-lived HS256 access JWT and return (token, expires_in_seconds)."""
    now = utc_now()
    expires_in = settings.access_token_expire_minutes * 60
    expires_at = now + timedelta(seconds=expires_in)
    payload = {
        "sub": str(user_id),
        "sid": str(session_id),
        "type": "access",
        "jti": str(uuid.uuid4()),
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    token = jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    return token, expires_in


def decode_access_token(token: str, settings: Settings) -> AccessTokenClaims:
    """Validate and decode an HS256 access JWT into typed claims."""
    payload = jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
        options={"require": ["sub", "sid", "type", "jti", "exp", "iat"]},
    )
    if payload.get("type") != "access":
        raise jwt.InvalidTokenError("Token type is not 'access'")
    return AccessTokenClaims(
        user_id=uuid.UUID(str(payload["sub"])),
        session_id=uuid.UUID(str(payload["sid"])),
        jti=str(payload["jti"]),
    )
