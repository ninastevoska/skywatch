"""Main entry point for the SkyWatch backend."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from contextlib import asynccontextmanager

from app.api.auth import router as auth_router
from app.api.health import router as health_router
from app.api.events import router as events_router
from app.api.news import router as news_router
from app.api.observation_conditions import (
    router as observation_conditions_router,
)
from app.api.locations import router as locations_router
from app.api.tourism import router as tourism_router
from app.api.destinations import router as destinations_router
from app.api.users import router as users_router
from app.api.saved import router as saved_router
from app.api.plans import router as plans_router
from app.api.ai import router as ai_router
from app.api.data_exchange import router as data_exchange_router
from app.api.astronomy import router as astronomy_router

from app.config import get_settings
from app.scheduler import start_scheduler


settings = get_settings()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage background jobs during the application lifecycle."""

    scheduler = None

    if settings.scheduler_enabled:
        scheduler = start_scheduler()

    try:
        yield
    finally:
        if scheduler is not None:
            scheduler.shutdown()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Central application backend for SkyWatch.",
    debug=settings.debug,
    lifespan=lifespan,
)

# Configure cross-origin requests from the frontend.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """Return validation errors without exposing sensitive input."""

    errors = []

    for error in exc.errors():
        message = error["msg"]

        if "password" in error["loc"]:
            message = "Invalid password input."

        errors.append({
            "loc": error["loc"],
            "msg": message,
            "type": error["type"],
        })

    return JSONResponse(
        status_code=422,
        content={"detail": errors},
    )


# Register API routers.
app.include_router(health_router, prefix=settings.api_prefix)
app.include_router(auth_router, prefix=settings.api_prefix)
app.include_router(events_router, prefix=settings.api_prefix)
app.include_router(news_router, prefix=settings.api_prefix)
app.include_router(locations_router, prefix=settings.api_prefix)
app.include_router(tourism_router, prefix=settings.api_prefix)
app.include_router(
    observation_conditions_router,
    prefix=settings.api_prefix,
)
app.include_router(destinations_router, prefix=settings.api_prefix)
app.include_router(users_router, prefix=settings.api_prefix)
app.include_router(saved_router, prefix=settings.api_prefix)
app.include_router(plans_router, prefix=settings.api_prefix)
app.include_router(ai_router, prefix=settings.api_prefix)
app.include_router(
    data_exchange_router,
    prefix=settings.api_prefix,
)
app.include_router(
    astronomy_router,
    prefix=settings.api_prefix,
)


@app.get("/", tags=["General"])
def root() -> dict[str, str]:
    """Return basic application information."""
    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "documentation": "/docs",
    }