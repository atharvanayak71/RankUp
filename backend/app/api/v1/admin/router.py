"""Admin API routes (/api/v1/admin)."""

from fastapi import APIRouter, Depends, status

from app.api.dependencies import require_admin
from app.models.identity import User
from app.schemas.admin import AdminPingResponse

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get(
    "/ping",
    response_model=AdminPingResponse,
    status_code=status.HTTP_200_OK,
    summary="Verify administrator RBAC access",
)
def admin_ping(_admin_user: User = Depends(require_admin)) -> AdminPingResponse:
    return AdminPingResponse()
