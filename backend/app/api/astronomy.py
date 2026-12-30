"""API endpoints for astronomical observability."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from app.clients.spacecatalog import (
    SpaceCatalogClient,
    SpaceCatalogError,
)

from app.schemas.astronomy import (
    EphemerisRequest,
    EphemerisResponse,
)


router = APIRouter(
    prefix="/astronomy",
    tags=["Astronomical Observability"],
)

spacecatalog_client = SpaceCatalogClient()


@router.get(
    "/ephemeris",
    response_model=EphemerisResponse,
)
def get_ephemeris(
    request: Annotated[EphemerisRequest, Query()],
) -> EphemerisResponse:
    """Retrieve astronomical data for a selected target and location."""

    try:
        return spacecatalog_client.get_ephemeris(request)

    except SpaceCatalogError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=str(exc),
        ) from exc