"""Database connectivity health check router."""

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from core.database import check_database_connection
from schemas.database import DatabaseHealthResponse, DatabaseUnhealthyResponse

router = APIRouter(tags=["Health"])


@router.get(
    "/health/db",
    summary="Database Health Check",
    response_model=DatabaseHealthResponse,
    responses={
        503: {
            "model": DatabaseUnhealthyResponse,
            "description": "Database is unreachable or unhealthy",
        }
    },
)
async def database_health_check():
    """Verify live async database connectivity via ``SELECT 1``.

    Note: ``SELECT 1`` verifies connectivity only. Use Alembic migration checks
    (``alembic current`` / ``alembic check``) to verify schema readiness.
    """
    is_healthy, db_type = await check_database_connection()
    if is_healthy:
        return DatabaseHealthResponse(
            status="healthy",
            database="connected",
            database_type=db_type,
        )

    return JSONResponse(
        status_code=503,
        content=DatabaseUnhealthyResponse(
            status="unhealthy",
            database="disconnected",
        ).model_dump(),
    )
