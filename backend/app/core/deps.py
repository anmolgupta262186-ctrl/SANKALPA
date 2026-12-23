import uuid
from dataclasses import dataclass
from typing import Annotated

import jwt
from fastapi import Depends, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.database import get_db
from app.core.errors import AppError
from app.core.security import decode_access_token
from app.modules.auth import service as auth_service
from app.modules.auth.models import User

CSRF_HEADER_NAME = "X-Requested-With"
CSRF_HEADER_VALUE = "sankalpa-web"

_bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthenticatedSession:
    """Authenticated user paired with the access token's session and family IDs."""

    user: User
    session_id: uuid.UUID
    family_id: uuid.UUID


def get_app_settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


def require_csrf_header(request: Request) -> None:
    """Protect cookie-authenticated endpoints against cross-site form requests."""
    if request.headers.get(CSRF_HEADER_NAME) != CSRF_HEADER_VALUE:
        raise AppError(
            status_code=status.HTTP_403_FORBIDDEN,
            code="CSRF_HEADER_MISSING",
            message=f"Missing or invalid {CSRF_HEADER_NAME} header.",
        )


def get_current_auth(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> AuthenticatedSession:
    """Authenticate request via Bearer access JWT and return active user + session metadata."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="UNAUTHORIZED",
            message="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        claims = decode_access_token(credentials.credentials, settings)
    except (jwt.PyJWTError, ValueError) as exc:
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="INVALID_ACCESS_TOKEN",
            message="Access token is invalid or expired.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    resolved = auth_service.resolve_active_session_and_user(
        db,
        user_id=claims.user_id,
        session_id=claims.session_id,
    )
    if resolved is None:
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="INVALID_ACCESS_TOKEN",
            message="Access token session is invalid, expired, or revoked.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    session_row, user = resolved
    if not user.is_active:
        raise AppError(
            status_code=status.HTTP_403_FORBIDDEN,
            code="ACCOUNT_INACTIVE",
            message="Account is disabled.",
        )
    return AuthenticatedSession(
        user=user,
        session_id=session_row.id,
        family_id=session_row.family_id,
    )


def get_current_user(
    auth: Annotated[AuthenticatedSession, Depends(get_current_auth)],
) -> User:
    """Authenticate request via Bearer access JWT and return active User."""
    return auth.user
