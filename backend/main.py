"""TalentOrbit FastAPI application entrypoint."""

import logging
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError

from ai.llm_engine import llm_engine
from ai.rag.vector_store import vector_store
from core.config import settings
from core.database import dispose_engine
from routers.analytics import router as analytics_router
from routers.assessments import router as assessments_router
from routers.auth import router as auth_router
from routers.career_twin import router as career_twin_router
from routers.dashboard import router as dashboard_router
from routers.database import router as database_router
from routers.goals import router as goals_router
from routers.health import router as health_router
from routers.interview_phase10_3 import router as interview_phase10_3_router
from routers.interviews import router as interviews_router
from routers.rag import router as rag_router
from routers.readiness import router as readiness_router
from routers.resume import router as resume_router
from routers.roadmaps import router as roadmaps_router
from routers.scenarios import router as scenarios_router
from routers.skill_gap import router as skill_gap_router
from routers.users import router as users_router

_SENSITIVE_ERROR_FIELDS = {
    "password",
    "current_password",
    "new_password",
    "refresh_token",
    "access_token",
    "hashed_password",
}


def configure_logging() -> logging.Logger:
    """Configure structured console logging for the application."""
    log_level = logging.DEBUG if settings.DEBUG else logging.INFO
    logging.basicConfig(
        level=log_level,
        format='{"timestamp": "%(asctime)s", "level": "%(levelname)s", "logger": "%(name)s", "message": "%(message)s"}',
        datefmt="%Y-%m-%dT%H:%M:%S%z",
        stream=sys.stdout,
        force=True,
    )
    return logging.getLogger("talentorbit")


logger = configure_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown lifecycle hooks."""
    logger.info(
        "Starting %s API v%s in %s mode (database=%s)",
        settings.APP_NAME,
        settings.APP_VERSION,
        settings.ENVIRONMENT,
        settings.database_type,
    )
    try:
        yield
    finally:
        vector_store.close()
        await llm_engine.close()
        await dispose_engine()
        logger.info("Shutting down %s API", settings.APP_NAME)


def _redact_validation_errors(errors: list[dict]) -> list[dict]:
    """Strip sensitive input values (passwords/tokens) from 422 validation payloads."""
    sanitized: list[dict] = []
    for err in errors:
        item = {
            "type": err.get("type"),
            "loc": err.get("loc"),
            "msg": err.get("msg"),
        }
        loc_parts = {str(part).lower() for part in err.get("loc", ())}
        if "input" in err and not (loc_parts & _SENSITIVE_ERROR_FIELDS):
            inp = err["input"]
            if isinstance(inp, dict):
                item["input"] = {
                    k: ("[REDACTED]" if str(k).lower() in _SENSITIVE_ERROR_FIELDS else v)
                    for k, v in inp.items()
                }
            else:
                item["input"] = inp
        elif loc_parts & _SENSITIVE_ERROR_FIELDS:
            item["input"] = "[REDACTED]"
        sanitized.append(item)
    return sanitized


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    application = FastAPI(
        title="TalentOrbit API",
        version=settings.APP_VERSION,
        description="AI-Powered Personalized Growth and Career Intelligence Platform",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization", "Accept"],
    )

    application.include_router(health_router)
    application.include_router(database_router)
    application.include_router(auth_router)
    application.include_router(users_router)
    application.include_router(resume_router)
    application.include_router(rag_router)
    application.include_router(skill_gap_router)
    application.include_router(roadmaps_router)
    application.include_router(assessments_router)
    application.include_router(interview_phase10_3_router)
    application.include_router(career_twin_router)
    application.include_router(readiness_router)
    application.include_router(scenarios_router)
    application.include_router(dashboard_router)
    application.include_router(analytics_router)
    application.include_router(goals_router)
    application.include_router(interviews_router)

    @application.get("/", tags=["Root"], summary="API Welcome")
    async def root() -> dict[str, str]:
        """Return basic API metadata."""
        return {
            "message": "Welcome to TalentOrbit API",
            "version": settings.APP_VERSION,
        }

    @application.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={"detail": _redact_validation_errors(list(exc.errors()))},
        )

    @application.exception_handler(OperationalError)
    async def database_operational_error_handler(
        request: Request, exc: OperationalError
    ) -> JSONResponse:
        logger.error("Database operational error on %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=503,
            content={"detail": "Database service temporarily unavailable."},
        )

    @application.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.error(
            "Unhandled exception on %s %s: %s",
            request.method,
            request.url.path,
            type(exc).__name__,
        )
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error"},
        )

    return application


app = create_app()
