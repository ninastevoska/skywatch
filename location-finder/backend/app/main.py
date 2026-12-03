import uvicorn

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.api.destinations import router as destinations_router

import logging

from contextlib import asynccontextmanager
from threading import Event, Thread

from app.destination_messaging import consume_destination_results

from app.config import settings
from app.api.health import router as health_router
from app.api.locations import router as locations_router
from app.api.discovery import router as discovery_router
from app.api.routes import router as routes_router
from shared.config import PROJECT_ROOT


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage the destination result consumer lifecycle."""

    stop_event = Event()

    consumer_thread = Thread(
        target=consume_destination_results,
        args=(stop_event,),
        name="destination-result-consumer",
        daemon=True,
    )

    consumer_thread.start()

    try:
        yield

    finally:
        stop_event.set()
        consumer_thread.join(timeout=5)

app = FastAPI(
    title="SkyWatch Location Finder",
    description="Discover reachable locations for astronomical observations.",
    version="1.0.0",
    lifespan=lifespan,
)

# Register REST API routers.
app.include_router(health_router)
app.include_router(locations_router)
app.include_router(discovery_router)
app.include_router(routes_router)
app.include_router(destinations_router)


# Serve the frontend after registering all API routes.
frontend_directory = PROJECT_ROOT / "frontend"

app.mount(
    "/",
    StaticFiles(
        directory=frontend_directory,
        html=True,
    ),
    name="frontend",
)


def main() -> None:
    """Start the Location Finder API server."""

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )

    logging.getLogger("pika").setLevel(logging.WARNING)

    uvicorn.run(
        app,
        host=settings.app_host,
        port=settings.app_port,
        log_level="info",
    )


if __name__ == "__main__":
    main()