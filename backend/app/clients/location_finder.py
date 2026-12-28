"""REST client for the Location Finder service."""

from typing import TypeVar

import httpx
from pydantic import BaseModel

from app.config import get_settings
from app.schemas.locations import (
    DiscoveryRequest,
    DiscoveryResponse,
    GeocodingResponse,
    RouteRequest,
    RouteResponse,
)


ResponseModel = TypeVar("ResponseModel", bound=BaseModel)


class LocationFinderError(Exception):
    """Error received while communicating with Location Finder."""

    def __init__(self, status_code: int, message: str):
        self.status_code = status_code
        super().__init__(message)


class LocationFinderClient:
    def __init__(self):
        settings = get_settings()

        self.base_url = settings.location_finder_base_url
        self.timeout = settings.location_finder_timeout_seconds
        self.geocoding_timeout = (
            settings.location_finder_geocoding_timeout_seconds
        )

    async def search_locations(
        self,
        name: str,
        limit: int = 10,
    ) -> GeocodingResponse:
        """Search for geographic locations by name."""

        return await self._request(
            method="GET",
            path="/api/locations",
            response_model=GeocodingResponse,
            params={"name": name, "limit": limit},
            timeout=self.geocoding_timeout,
        )

    async def discover_locations(
        self,
        request: DiscoveryRequest,
    ) -> DiscoveryResponse:
        """Discover reachable candidate locations."""

        return await self._request(
            method="POST",
            path="/api/discover",
            response_model=DiscoveryResponse,
            data=request,
            timeout=self.timeout,
        )

    async def get_route(
        self,
        request: RouteRequest,
    ) -> RouteResponse:
        """Retrieve a navigation route."""

        return await self._request(
            method="POST",
            path="/api/route",
            response_model=RouteResponse,
            data=request,
            timeout=self.timeout,
        )

    async def _request(
        self,
        method: str,
        path: str,
        response_model: type[ResponseModel],
        timeout: float,
        params: dict[str, str | int] | None = None,
        data: BaseModel | None = None,
    ) -> ResponseModel:
        """Send an HTTP request and validate its response."""

        payload = (
            data.model_dump(mode="json")
            if data is not None
            else None
        )

        try:
            async with httpx.AsyncClient(
                base_url=self.base_url,
                timeout=timeout,
            ) as client:
                response = await client.request(
                    method=method,
                    url=path,
                    params=params,
                    json=payload,
                )

                response.raise_for_status()

                result = response.json()

                return response_model.model_validate(result)

        except httpx.TimeoutException as exc:
            raise LocationFinderError(
                504,
                "Location Finder request timed out.",
            ) from exc

        except httpx.ConnectError as exc:
            raise LocationFinderError(
                503,
                "Location Finder service is unavailable.",
            ) from exc

        except httpx.HTTPStatusError as exc:
            status_code = exc.response.status_code

            messages = {
                400: "Invalid location request.",
                422: "Invalid location search parameters.",
                503: "Location Finder service is unavailable.",
                504: "Location Finder request timed out.",
            }

            if status_code not in messages:
                status_code = 502

            raise LocationFinderError(
                status_code,
                messages.get(
                    status_code,
                    "Location Finder request failed.",
                ),
            ) from exc

        except httpx.RequestError as exc:
            raise LocationFinderError(
                502,
                "Communication with Location Finder failed.",
            ) from exc

        except ValueError as exc:
            raise LocationFinderError(
                502,
                "Invalid response from Location Finder.",
            ) from exc