"""User account API routes (/api/v1/users)."""

import uuid

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.core.rate_limit import get_rate_limiter
from app.models.identity import User
from app.schemas.users import (
    DeleteAccountRequest,
    UserMeResponse,
    UserPublicProfileResponse,
    UserUpdateRequest,
)
from app.services.users.service import delete_me, get_me, get_public_profile, update_me

router = APIRouter(prefix="/users", tags=["users"])


@router.get(
    "/me",
    response_model=UserMeResponse,
    status_code=status.HTTP_200_OK,
    summary="Get authenticated user profile and settings",
)
def read_current_user(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserMeResponse:
    return get_me(db, current_user)


@router.patch(
    "/me",
    response_model=UserMeResponse,
    status_code=status.HTTP_200_OK,
    summary="Update authenticated user profile and settings",
)
def update_current_user(
    payload: UserUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserMeResponse:
    return update_me(db, current_user, payload)


@router.delete(
    "/me",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Anonymize account, revoke sessions, and clear refresh cookie",
)
def delete_current_user(
    payload: DeleteAccountRequest,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    settings = get_settings()
    limiter = get_rate_limiter()
    limiter.check(
        f"delete_account:user:{current_user.id}",
        limit=settings.RATE_LIMIT_DELETE_ACCOUNT_PER_HOUR,
        window_seconds=3600,
    )
    delete_me(db, current_user, payload, response)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.get(
    "/{user_id}",
    response_model=UserPublicProfileResponse,
    status_code=status.HTTP_200_OK,
    summary="Get public user profile by UUID",
)
def read_public_user_profile(
    user_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> UserPublicProfileResponse:
    return get_public_profile(db, user_id)
