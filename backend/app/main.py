import logging
import time

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api.deps import get_db
from app.api.v1.router import api_router
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import setup_logging

setup_logging()
logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.PROJECT_NAME,
        version="0.1.0",
        description="Neighborhood Library Service — manage books, members, and loans.",
        openapi_url="/openapi.json",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    app.include_router(api_router, prefix=settings.API_V1_PREFIX)

    @app.middleware("http")
    async def log_requests(request: Request, call_next) -> Response:  # type: ignore[no-untyped-def]
        start = time.perf_counter()
        response: Response = await call_next(request)
        elapsed_ms = (time.perf_counter() - start) * 1000
        logger.info(
            "%s %s %d (%.1fms)",
            request.method,
            request.url.path,
            response.status_code,
            elapsed_ms,
        )
        return response

    @app.on_event("startup")
    def on_startup() -> None:
        logger.info("Starting %s", settings.PROJECT_NAME)
        logger.info("API prefix: %s", settings.API_V1_PREFIX)
        logger.info("CORS origins: %s", settings.cors_origins_list)
        logger.info("Loan period: %d days", settings.LOAN_PERIOD_DAYS)
        logger.info("Log level: %s", settings.LOG_LEVEL)

    @app.get("/health", tags=["meta"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/health/ready", tags=["meta"])
    def ready() -> dict[str, str]:
        db = next(get_db())
        try:
            db.execute(text("SELECT 1"))
            return {"status": "ready"}
        finally:
            db.close()

    @app.get("/", tags=["meta"])
    def root() -> dict[str, str]:
        return {
            "service": settings.PROJECT_NAME,
            "docs": "/docs",
            "api": settings.API_V1_PREFIX,
        }

    return app


app = create_app()
