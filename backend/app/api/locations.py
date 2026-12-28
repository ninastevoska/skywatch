"""API endpoints for location search, discovery and routing."""

from fastapi import APIRouter, HTTPException, Query

from app.clients.location_finder import (
    LocationFinderClient,
    LocationFinderError,
)
from app.schemas.locations import (
    DiscoveryRequest,
    DiscoveryResponse,
    GeocodingResponse,
    RouteRequest,
    RouteResponse,
)


router = APIRouter(
    prefix="/locations",
    tags=["Location Explorer"],
)

location_client = LocationFinderClient()


@router.get("/search", response_model=GeocodingResponse)
async def search_locations(
    name: str = Query(min_length=2, max_length=100),
    limit: int = Query(default=10, ge=1, le=20),
) -> GeocodingResponse:
    """Search for geographic locations by name."""

    name = name.strip()

    if len(name) < 2:
        raise HTTPException(
            status_code=422,
            detail="Location name must contain at least two characters.",
        )

    try:
        return await location_client.search_locations(name, limit)

    except LocationFinderError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=str(exc),
        ) from exc


@router.post("/discover", response_model=DiscoveryResponse)
async def discover_locations(
    data: DiscoveryRequest,
) -> DiscoveryResponse:
    """Discover reachable observation locations."""

    try:
        return await location_client.discover_locations(data)

    except LocationFinderError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=str(exc),
        ) from exc


@router.post("/route", response_model=RouteResponse)
async def get_route(
    data: RouteRequest,
) -> RouteResponse:
    """Calculate a navigation route."""

    try:
        return await location_client.get_route(data)

    except LocationFinderError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=str(exc),
        ) from exc