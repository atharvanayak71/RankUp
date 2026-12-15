from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging, get_logger


def create_app() -> FastAPI:
    """Create and configure the RankUp FastAPI application."""
    settings = get_settings()
    configure_logging(settings.ENVIRONMENT)
    logger = get_logger("rankup.app")

    app = FastAPI(
        title="RankUp API",
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.FRONTEND_ORIGIN],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Requested-With", "Origin"],
    )

    register_exception_handlers(app)
    app.include_router(api_router, prefix="/api/v1")

    logger.info(
        "RankUp API initialized",
        extra={"context": {"environment": settings.ENVIRONMENT}},
    )
    return app


app = create_app()
