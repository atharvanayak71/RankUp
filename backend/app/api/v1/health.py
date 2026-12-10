from datetime import datetime, timezone

from fastapi import APIRouter

from app.core.database import check_db_health

router = APIRouter()


@router.get("/health", summary="Application liveness check")
def health_check() -> dict[str, str]:
    return {
        "status": "ok",
        "service": "rankup-api",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/health/db", summary="Database connectivity readiness check")
def database_health_check() -> dict[str, str]:
    check_db_health()
    return {
        "status": "ok",
        "database": "connected",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
