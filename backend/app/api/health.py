"""Health check endpoint for the SkyWatch backend."""

from fastapi import APIRouter, Depends

from app.config import Settings, get_settings


router = APIRouter(tags=["Health"])


@router.get("/health")
def health_check(settings: Settings = Depends(get_settings)) -> dict[str, str]:
    """Return the current application status."""
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.app_env,
    }
