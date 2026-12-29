"""REST client for the Astro Destination service."""

from typing import TypeVar

import httpx
from pydantic import BaseModel

from app.config import get_settings
from app.schemas.tourism import (
    MunicipalitiesResponse,
    AvailableYearsResponse,
    MonthlyOvernightsResponse,
    MunicipalityComparisonResponse,
    ExtremeMonthsResponse,
    AnnualTrendsResponse,
)


ResponseModel = TypeVar("ResponseModel", bound=BaseModel)


class AstroDestinationError(Exception):
    """Error received while communicating with Astro Destination."""

    def __init__(self, status_code: int, message: str):
        self.status_code = status_code
        super().__init__(message)


class AstroDestinationClient:
    def __init__(self):
        settings = get_settings()

        self.base_url = settings.astro_destination_base_url
        self.timeout = settings.astro_destination_timeout_seconds

    async def get_municipalities(self) -> MunicipalitiesResponse:
        """Retrieve available municipalities."""

        return await self._get(
            path="/api/municipalities",
            response_model=MunicipalitiesResponse,
        )

    async def get_years(
        self,
        municipality: str,
    ) -> AvailableYearsResponse:
        """Retrieve available years for a municipality."""

        return await self._get(
            path="/api/years",
            response_model=AvailableYearsResponse,
            params={"municipality": municipality},
        )

    async def get_monthly_overnights(
        self,
        municipality: str,
        year: int,
    ) -> MonthlyOvernightsResponse:
        """Retrieve monthly overnight stays."""

        return await self._get(
            path="/api/monthly",
            response_model=MonthlyOvernightsResponse,
            params={
                "municipality": municipality,
                "year": year,
            },
        )

    async def compare_municipalities(
        self,
        first: str,
        second: str,
        year: int,
    ) -> MunicipalityComparisonResponse:
        """Compare monthly overnight stays."""

        return await self._get(
            path="/api/compare",
            response_model=MunicipalityComparisonResponse,
            params={
                "first": first,
                "second": second,
                "year": year,
            },
        )

    async def get_extreme_months(
        self,
        municipality: str,
        year: int,
    ) -> ExtremeMonthsResponse:
        """Retrieve the busiest and quietest months."""

        return await self._get(
            path="/api/extremes",
            response_model=ExtremeMonthsResponse,
            params={
                "municipality": municipality,
                "year": year,
            },
        )

    async def get_annual_trends(
        self,
        municipality: str,
    ) -> AnnualTrendsResponse:
        """Retrieve annual tourism trends."""

        return await self._get(
            path="/api/trends",
            response_model=AnnualTrendsResponse,
            params={"municipality": municipality},
        )

    async def _get(
        self,
        path: str,
        response_model: type[ResponseModel],
        params: dict[str, str | int] | None = None,
    ) -> ResponseModel:
        """Send an HTTP GET request and validate its response."""

        try:
            async with httpx.AsyncClient(
                base_url=self.base_url,
                timeout=self.timeout,
            ) as client:
                response = await client.get(
                    path,
                    params=params,
                )

                response.raise_for_status()

                data = response.json()

                return response_model.model_validate(data)

        except httpx.TimeoutException as exc:
            raise AstroDestinationError(
                504,
                "Tourism data request timed out.",
            ) from exc

        except httpx.ConnectError as exc:
            raise AstroDestinationError(
                503,
                "Astro Destination service is unavailable.",
            ) from exc

        except httpx.HTTPStatusError as exc:
            status_code = exc.response.status_code

            messages = {
                400: "Invalid tourism data selection.",
                422: "Invalid tourism request parameters.",
                503: "Tourism data is unavailable.",
                504: "Tourism data request timed out.",
            }

            if status_code not in messages:
                status_code = 502

            raise AstroDestinationError(
                status_code,
                messages.get(
                    status_code,
                    "Tourism data request failed.",
                ),
            ) from exc

        except httpx.RequestError as exc:
            raise AstroDestinationError(
                502,
                "Communication with Astro Destination failed.",
            ) from exc

        except ValueError as exc:
            raise AstroDestinationError(
                502,
                "Invalid response from Astro Destination.",
            ) from exc