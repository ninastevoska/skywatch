"""Main entry point for the SkyWatch backend."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.health import router as health_router
from app.config import get_settings


settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Central application backend for SkyWatch.",
    debug=settings.debug,
)

# Configure cross-origin requests from the frontend.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routers.
app.include_router(health_router, prefix=settings.api_prefix)


@app.get("/", tags=["General"])
def root() -> dict[str, str]:
    """Return basic application information."""
    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "documentation": "/docs",
    }
