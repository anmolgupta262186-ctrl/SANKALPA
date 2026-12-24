import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.database import get_db
from app.core.deps import (
    AuthenticatedSession,
    get_app_settings,
    get_current_auth,
    get_current_user,
    require_csrf_header,
)
from app.core.email import EmailProvider
from app.core.errors import AppError
from app.modules.auth import service
from app.modules.auth.models import User
from app.modules.auth.schemas import (
    AuthTokenResponse,
    ChangePasswordRequest,
    ChangePasswordResponse,
    DeleteAccountRequest,
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    LoginRequest,
    RecoveryStatusResponse,
    ResetPasswordRequest,
    ResetPasswordResponse,
    RevokeOtherSessionsResponse,
    SessionPublic,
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


def _enforce_rate_limit(
    limiter: service.SlidingWindowRateLimiter | None,
    key: str,
    settings: Settings,
    message: str,
) -> None:
    if not settings.rate_limit_enabled or limiter is None:
        return
    allowed, retry_after = limiter.check_and_record(key)
    if not allowed:
        raise AppError(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            code="RATE_LIMITED",
            message=message,
            headers={"Retry-After": str(max(1, retry_after))},
        )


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
    setup_limiter: service.SlidingWindowRateLimiter | None = getattr(
        request.app.state, "setup_ip_rate_limiter", None
    )
    _enforce_rate_limit(
        setup_limiter,
        ip_address or "unknown",
        settings,
        "Too many setup attempts. Please try again later.",
    )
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
    ip_key = ip_address or "unknown"
    account_key = f"{ip_key}:{payload.email.strip().lower()}"
    ip_limiter: service.SlidingWindowRateLimiter | None = getattr(
        request.app.state, "login_ip_rate_limiter", None
    )
    failed_limiter: service.SlidingWindowRateLimiter | None = getattr(
        request.app.state, "login_failed_account_limiter", None
    )
    _enforce_rate_limit(
        ip_limiter,
        ip_key,
        settings,
        "Too many sign-in attempts. Please try again later.",
    )
    if settings.rate_limit_enabled and failed_limiter is not None:
        blocked, retry_after = failed_limiter.is_blocked(account_key)
        if blocked:
            raise AppError(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                code="RATE_LIMITED",
                message="Too many failed sign-in attempts. Please try again later.",
                headers={"Retry-After": str(max(1, retry_after))},
            )
    try:
        token_response, raw_refresh = service.login(
            db,
            payload,
            settings,
            user_agent=user_agent,
            ip_address=ip_address,
        )
    except AppError as exc:
        if (
            settings.rate_limit_enabled
            and exc.code == "INVALID_CREDENTIALS"
            and failed_limiter is not None
        ):
            failed_limiter.record(account_key)
        raise
    if failed_limiter is not None:
        failed_limiter.clear(account_key)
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


@router.get("/auth/recovery-status", response_model=RecoveryStatusResponse)
def recovery_status(
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> RecoveryStatusResponse:
    """Report whether optional email password recovery is enabled (zero user data)."""
    return RecoveryStatusResponse(email_recovery_enabled=settings.email_recovery_enabled)


@router.post(
    "/auth/forgot-password",
    response_model=ForgotPasswordResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> ForgotPasswordResponse:
    """Request an optional password reset email (503 when disabled, uniform 202 when enabled)."""
    response.headers["Referrer-Policy"] = "no-referrer"
    user_agent, ip_address = _client_meta(request)
    email_provider: EmailProvider | None = getattr(request.app.state, "email_provider", None)
    rate_limiter: service.SlidingWindowRateLimiter = request.app.state.reset_ip_rate_limiter
    return service.request_password_reset(
        db,
        payload,
        settings,
        email_provider,
        rate_limiter,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.post("/auth/reset-password", response_model=ResetPasswordResponse)
def reset_password(
    payload: ResetPasswordRequest,
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> ResetPasswordResponse:
    """Consume a single-use reset token, update password, and revoke all active sessions."""
    response.headers["Referrer-Policy"] = "no-referrer"
    _user_agent, ip_address = _client_meta(request)
    confirm_limiter: service.SlidingWindowRateLimiter | None = getattr(
        request.app.state, "reset_confirm_ip_rate_limiter", None
    )
    _enforce_rate_limit(
        confirm_limiter,
        ip_address or "unknown",
        settings,
        "Too many password reset attempts. Please try again later.",
    )
    result = service.confirm_password_reset(db, payload)
    _clear_refresh_cookie(response, settings)
    return result


@router.post(
    "/auth/change-password",
    response_model=ChangePasswordResponse,
    dependencies=[Depends(require_csrf_header)],
)
def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    response: Response,
    auth: Annotated[AuthenticatedSession, Depends(get_current_auth)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> ChangePasswordResponse:
    """Update password, revoke other sessions & reset tokens, and rotate current session."""
    user_agent, ip_address = _client_meta(request)
    pw_limiter: service.SlidingWindowRateLimiter | None = getattr(
        request.app.state, "change_password_user_limiter", None
    )
    _enforce_rate_limit(
        pw_limiter,
        str(auth.user.id),
        settings,
        "Too many password change attempts. Please try again later.",
    )
    result, new_raw_refresh = service.change_password(
        db,
        auth.user,
        current_family_id=auth.family_id,
        payload=payload,
        settings=settings,
        user_agent=user_agent,
        ip_address=ip_address,
    )
    _set_refresh_cookie(response, new_raw_refresh, settings)
    return result


@router.get("/auth/sessions", response_model=list[SessionPublic])
def list_sessions(
    auth: Annotated[AuthenticatedSession, Depends(get_current_auth)],
    db: Annotated[Session, Depends(get_db)],
) -> list[SessionPublic]:
    """List active sessions for the authenticated user (never exposes token_hash)."""
    return service.list_active_sessions(
        db,
        auth.user.id,
        current_session_id=auth.session_id,
        current_family_id=auth.family_id,
    )


@router.post(
    "/auth/sessions/revoke-others",
    response_model=RevokeOtherSessionsResponse,
    dependencies=[Depends(require_csrf_header)],
)
def revoke_other_sessions(
    auth: Annotated[AuthenticatedSession, Depends(get_current_auth)],
    db: Annotated[Session, Depends(get_db)],
) -> RevokeOtherSessionsResponse:
    """Revoke all active sessions except the current session family."""
    count = service.revoke_other_sessions(
        db,
        auth.user.id,
        current_family_id=auth.family_id,
    )
    return RevokeOtherSessionsResponse(revoked_count=count)


@router.delete(
    "/auth/sessions/{session_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_csrf_header)],
)
def revoke_session(
    session_id: uuid.UUID,
    response: Response,
    auth: Annotated[AuthenticatedSession, Depends(get_current_auth)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> Response:
    """Revoke a single active session owned by the authenticated user."""
    was_current = service.revoke_single_session(
        db,
        auth.user.id,
        target_session_id=session_id,
        current_session_id=auth.session_id,
        current_family_id=auth.family_id,
    )
    if was_current:
        _clear_refresh_cookie(response, settings)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.delete(
    "/account",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_csrf_header)],
)
def delete_account(
    payload: DeleteAccountRequest,
    request: Request,
    response: Response,
    auth: Annotated[AuthenticatedSession, Depends(get_current_auth)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> Response:
    """Permanently delete the authenticated user account and all owned data."""
    del_limiter: service.SlidingWindowRateLimiter | None = getattr(
        request.app.state, "delete_account_user_limiter", None
    )
    _enforce_rate_limit(
        del_limiter,
        str(auth.user.id),
        settings,
        "Too many account deletion attempts. Please try again later.",
    )
    service.delete_account(db, auth.user, payload, settings)
    _clear_refresh_cookie(response, settings)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response
