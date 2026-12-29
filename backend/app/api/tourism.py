"""API endpoints for tourism analytics."""

from fastapi import APIRouter, HTTPException, Query

from app.clients.astro_destination import (
    AstroDestinationClient,
    AstroDestinationError,
)
from app.schemas.tourism import (
    MunicipalitiesResponse,
    AvailableYearsResponse,
    MonthlyOvernightsResponse,
    MunicipalityComparisonResponse,
    ExtremeMonthsResponse,
    AnnualTrendsResponse,
)


router = APIRouter(
    prefix="/tourism",
    tags=["Tourism Analytics"],
)

tourism_client = AstroDestinationClient()


@router.get(
    "/municipalities",
    response_model=MunicipalitiesResponse,
)
async def get_municipalities() -> MunicipalitiesResponse:
    """Retrieve available Slovenian municipalities."""

    try:
        return await tourism_client.get_municipalities()

    except AstroDestinationError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=str(exc),
        ) from exc


@router.get(
    "/years",
    response_model=AvailableYearsResponse,
)
async def get_years(
    municipality: str = Query(min_length=1),
) -> AvailableYearsResponse:
    """Retrieve available years for a municipality."""

    try:
        return await tourism_client.get_years(municipality)

    except AstroDestinationError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=str(exc),
        ) from exc


@router.get(
    "/monthly",
    response_model=MonthlyOvernightsResponse,
)
async def get_monthly_overnights(
    municipality: str = Query(min_length=1),
    year: int = Query(ge=1900, le=2200),
) -> MonthlyOvernightsResponse:
    """Retrieve monthly overnight stays."""

    try:
        return await tourism_client.get_monthly_overnights(
            municipality,
            year,
        )

    except AstroDestinationError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=str(exc),
        ) from exc


@router.get(
    "/compare",
    response_model=MunicipalityComparisonResponse,
)
async def compare_municipalities(
    first: str = Query(min_length=1),
    second: str = Query(min_length=1),
    year: int = Query(ge=1900, le=2200),
) -> MunicipalityComparisonResponse:
    """Compare monthly overnight stays in two municipalities."""

    try:
        return await tourism_client.compare_municipalities(
            first,
            second,
            year,
        )

    except AstroDestinationError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=str(exc),
        ) from exc


@router.get(
    "/extremes",
    response_model=ExtremeMonthsResponse,
)
async def get_extreme_months(
    municipality: str = Query(min_length=1),
    year: int = Query(ge=1900, le=2200),
) -> ExtremeMonthsResponse:
    """Retrieve the busiest and quietest tourism months."""

    try:
        return await tourism_client.get_extreme_months(
            municipality,
            year,
        )

    except AstroDestinationError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=str(exc),
        ) from exc


@router.get(
    "/trends",
    response_model=AnnualTrendsResponse,
)
async def get_annual_trends(
    municipality: str = Query(min_length=1),
) -> AnnualTrendsResponse:
    """Retrieve annual tourism trends."""

    try:
        return await tourism_client.get_annual_trends(
            municipality
        )

    except AstroDestinationError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=str(exc),
        ) from exc