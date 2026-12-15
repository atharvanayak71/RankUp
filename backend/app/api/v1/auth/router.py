"""Authentication API routes (/api/v1/auth)."""

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies import (
    get_current_user,
    get_refresh_cookie,
    verify_csrf_for_cookie_endpoint,
)
from app.core.config import get_settings
from app.core.database import get_db
from app.core.rate_limit import get_client_ip, get_rate_limiter
from app.models.identity import User
from app.schemas.auth import (
    AuthResponse,
    ChangePasswordRequest,
    LoginRequest,
    RegisterRequest,
    TokenResponse,
)
from app.services.auth.service import (
    change_password,
    login_user,
    logout_session,
    refresh_session,
    register_user,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
)
def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    settings = get_settings()
    limiter = get_rate_limiter()
    client_ip = get_client_ip(request)
    limiter.check(
        f"register:ip:{client_ip}",
        limit=settings.RATE_LIMIT_REGISTER_PER_HOUR,
        window_seconds=3600,
    )
    return register_user(
        db,
        payload,
        response,
        user_agent=request.headers.get("user-agent"),
    )


@router.post(
    "/login",
    response_model=AuthResponse,
    status_code=status.HTTP_200_OK,
    summary="Sign in with username or email",
)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    settings = get_settings()
    limiter = get_rate_limiter()
    client_ip = get_client_ip(request)
    norm_identifier = payload.identifier.strip().lower()

    limiter.check(
        f"login:ip:{client_ip}",
        limit=settings.RATE_LIMIT_LOGIN_IP_PER_15M,
        window_seconds=900,
    )
    limiter.check(
        f"login:id:{norm_identifier}",
        limit=settings.RATE_LIMIT_LOGIN_IDENTIFIER_PER_15M,
        window_seconds=900,
    )
    return login_user(
        db,
        payload,
        response,
        user_agent=request.headers.get("user-agent"),
    )


@router.post(
    "/refresh",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Rotate refresh cookie and issue a new access token",
)
def refresh(
    request: Request,
    response: Response,
    _: None = Depends(verify_csrf_for_cookie_endpoint),
    raw_refresh: str | None = Depends(get_refresh_cookie),
    db: Session = Depends(get_db),
) -> TokenResponse:
    settings = get_settings()
    limiter = get_rate_limiter()
    client_ip = get_client_ip(request)
    limiter.check(
        f"refresh:ip:{client_ip}",
        limit=settings.RATE_LIMIT_REFRESH_PER_HOUR,
        window_seconds=3600,
    )
    return refresh_session(
        db,
        raw_refresh,
        response,
        user_agent=request.headers.get("user-agent"),
    )


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Revoke refresh token family and clear cookie",
)
def logout(
    response: Response,
    _: None = Depends(verify_csrf_for_cookie_endpoint),
    raw_refresh: str | None = Depends(get_refresh_cookie),
    db: Session = Depends(get_db),
) -> Response:
    logout_session(db, raw_refresh, response)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.post(
    "/change-password",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Change password and revoke all refresh sessions",
)
def change_password_route(
    payload: ChangePasswordRequest,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    settings = get_settings()
    limiter = get_rate_limiter()
    limiter.check(
        f"change_password:user:{current_user.id}",
        limit=settings.RATE_LIMIT_CHANGE_PASSWORD_PER_HOUR,
        window_seconds=3600,
    )
    change_password(db, current_user, payload, response)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response
