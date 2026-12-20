from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.database import get_db
from app.core.deps import get_app_settings, get_current_user, require_csrf_header
from app.core.errors import AppError
from app.modules.auth import service
from app.modules.auth.models import User
from app.modules.auth.schemas import (
    AuthTokenResponse,
    LoginRequest,
    SetupRequest,
    SetupStatusResponse,
    UserPublic,
)

router = APIRouter(tags=["auth"])

_REFRESH_COOKIE_PATH = "/api/v1/auth"


def _set_refresh_cookie(response: Response, raw_token: str, settings: Settings) -> None:
    response.set_cookie(
        key=settings.refresh_cookie_name,
        value=raw_token,
        max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        path=_REFRESH_COOKIE_PATH,
    )


def _clear_refresh_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        key=settings.refresh_cookie_name,
        path=_REFRESH_COOKIE_PATH,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
    )


def _client_meta(request: Request) -> tuple[str | None, str | None]:
    user_agent = request.headers.get("user-agent")
    ip_address = request.client.host if request.client else None
    return user_agent, ip_address


@router.get("/setup/status", response_model=SetupStatusResponse)
def setup_status(db: Annotated[Session, Depends(get_db)]) -> SetupStatusResponse:
    """Report whether the local installation has completed first-run setup."""
    return SetupStatusResponse(initialized=service.is_initialized(db))


@router.post("/setup", response_model=AuthTokenResponse, status_code=status.HTTP_201_CREATED)
def setup(
    payload: SetupRequest,
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> AuthTokenResponse:
    """One-time onboarding creating primary user, settings, and initial session."""
    user_agent, ip_address = _client_meta(request)
    token_response, raw_refresh = service.run_setup(
        db,
        payload,
        settings,
        user_agent=user_agent,
        ip_address=ip_address,
    )
    _set_refresh_cookie(response, raw_refresh, settings)
    return token_response


@router.post("/auth/login", response_model=AuthTokenResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> AuthTokenResponse:
    """Authenticate credentials and issue access JWT + HttpOnly opaque refresh cookie."""
    user_agent, ip_address = _client_meta(request)
    token_response, raw_refresh = service.login(
        db,
        payload,
        settings,
        user_agent=user_agent,
        ip_address=ip_address,
    )
    _set_refresh_cookie(response, raw_refresh, settings)
    return token_response


@router.post(
    "/auth/refresh",
    response_model=AuthTokenResponse,
    dependencies=[Depends(require_csrf_header)],
)
def refresh(
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> AuthTokenResponse:
    """Rotate persistent opaque refresh token cookie and issue a fresh access JWT."""
    raw_token = request.cookies.get(settings.refresh_cookie_name)
    user_agent, ip_address = _client_meta(request)
    try:
        token_response, new_raw_refresh = service.refresh_session(
            db,
            raw_token,
            settings,
            user_agent=user_agent,
            ip_address=ip_address,
        )
    except AppError:
        _clear_refresh_cookie(response, settings)
        raise
    _set_refresh_cookie(response, new_raw_refresh, settings)
    return token_response


@router.post(
    "/auth/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_csrf_header)],
)
def logout(
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> Response:
    """Persistently revoke active refresh session and clear cookie."""
    raw_token = request.cookies.get(settings.refresh_cookie_name)
    service.logout(db, raw_token)
    _clear_refresh_cookie(response, settings)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.get("/auth/me", response_model=UserPublic)
def me(current_user: Annotated[User, Depends(get_current_user)]) -> UserPublic:
    """Return currently authenticated user profile."""
    return service.to_user_public(current_user)
