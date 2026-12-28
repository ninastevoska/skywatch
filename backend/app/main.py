"""Main entry point for the SkyWatch backend."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.auth import router as auth_router
from app.api.health import router as health_router
from app.api.events import router as events_router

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

@app.get("/", tags=["General"])
def root() -> dict[str, str]:
    """Return basic application information."""
    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "documentation": "/docs",
    }