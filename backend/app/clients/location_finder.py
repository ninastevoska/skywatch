"""REST client for the Location Finder service."""

from typing import TypeVar

import httpx
from pydantic import BaseModel
from uuid import UUID

from app.config import get_settings
from app.schemas.locations import (
    DiscoveryRequest,
    DiscoveryResponse,
    GeocodingResponse,
    RouteRequest,
    RouteResponse,
)

from app.schemas.tourism import (
    DestinationRequest,
    DestinationAcceptedResponse,
    DestinationResult,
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
        self.destination_timeout = (
            settings.location_finder_destination_timeout_seconds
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

    async def request_destination(
        self,
        request: DestinationRequest,
    ) -> DestinationAcceptedResponse:
        """Request asynchronous destination analysis."""

        return await self._request(
            method="POST",
            path="/api/destinations",
            response_model=DestinationAcceptedResponse,
            data=request,
            timeout=self.destination_timeout,
        )

    async def get_destination_result(
        self,
        request_id: UUID,
    ) -> DestinationResult:
        """Receive and validate a destination analysis SSE result."""

        try:
            async with httpx.AsyncClient(
                base_url=self.base_url,
                timeout=self.destination_timeout,
            ) as client:

                async with client.stream(
                    "GET",
                    f"/api/destinations/{request_id}/stream",
                ) as response:

                    response.raise_for_status()

                    content_type = response.headers.get(
                        "content-type", ""
                    )

                    if not content_type.startswith("text/event-stream"):
                        raise LocationFinderError(
                            502,
                            "Invalid destination stream content type.",
                        )

                    data_lines = []

                    async for line in response.aiter_lines():

                        if line.startswith("data:"):
                            data_lines.append(line[5:].lstrip(" "))

                        elif line == "" and data_lines:
                            payload = "\n".join(data_lines)

                            result = DestinationResult.model_validate_json(
                                payload
                            )

                            if result.request_id != request_id:
                                raise LocationFinderError(
                                    502,
                                    "Destination request ID mismatch.",
                                )

                            return result

                    raise LocationFinderError(
                        502,
                        "Destination stream ended without a result.",
                    )

        except httpx.TimeoutException as exc:
            raise LocationFinderError(
                504,
                "Destination analysis request timed out.",
            ) from exc

        except httpx.ConnectError as exc:
            raise LocationFinderError(
                503,
                "Location Finder service is unavailable.",
            ) from exc

        except httpx.HTTPStatusError as exc:
            status_code = exc.response.status_code

            if status_code not in (503, 504):
                status_code = 502

            raise LocationFinderError(
                status_code,
                "Destination stream request failed.",
            ) from exc

        except httpx.RequestError as exc:
            raise LocationFinderError(
                502,
                "Destination stream communication failed.",
            ) from exc

        except ValueError as exc:
            raise LocationFinderError(
                502,
                "Invalid destination analysis result.",
            ) from exc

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