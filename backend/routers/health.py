"""Health check router for TalentOrbit backend."""

from fastapi import APIRouter

from core.config import settings

router = APIRouter(tags=["Health"])


@router.get("/health", summary="Health Check")
async def health_check() -> dict[str, str]:
    """Return service health status and version information."""
    return {
        "status": "healthy",
        "service": "TalentOrbit Backend",
        "version": settings.APP_VERSION,
    }
