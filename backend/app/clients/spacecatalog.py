"""REST client for the SpaceCatalog API."""

from datetime import date, timezone

import httpx

from app.config import get_settings
from app.schemas.astronomical_events import SpaceCatalogResponse
from app.schemas.astronomy import (
    EphemerisRequest,
    EphemerisResponse,
)


class SpaceCatalogError(Exception):
    """Raised when SpaceCatalog data cannot be retrieved or validated."""

    def __init__(
        self,
        message: str,
        status_code: int = 502,
    ):
        self.status_code = status_code
        super().__init__(message)


class SpaceCatalogClient:
    """Client for retrieving astronomical events."""

    def __init__(self) -> None:
        settings = get_settings()

        self.base_url = settings.spacecatalog_base_url.rstrip("/")
        self.timeout = 20.0
        self.limit = 500

    def get_events(
        self,
        from_date: date,
        to_date: date,
    ) -> SpaceCatalogResponse:
        """Retrieve events within a selected date range."""

        if from_date >= to_date:
            raise ValueError(
                "The start date must be before the end date."
            )

        params = {
            "from": from_date.isoformat(),
            "to": to_date.isoformat(),
            "limit": self.limit,
        }

        try:
            response = httpx.get(
                f"{self.base_url}/events",
                params=params,
                timeout=self.timeout,
            )

            response.raise_for_status()

        except httpx.HTTPError as exc:
            raise SpaceCatalogError(
                "Failed to retrieve events from SpaceCatalog."
            ) from exc

        try:
            data = SpaceCatalogResponse.model_validate(
                response.json()
            )

        except ValueError as exc:
            raise SpaceCatalogError(
                "SpaceCatalog returned invalid event data."
            ) from exc

        if data.meta.count != len(data.events):
            raise SpaceCatalogError(
                "Unexpected number of events in the response."
            )

        if data.meta.count >= data.meta.limit:
            raise SpaceCatalogError(
                "The SpaceCatalog response may be incomplete."
            )

        return data
    def get_ephemeris(
        self,
        request: EphemerisRequest,
    ) -> EphemerisResponse:
        """Retrieve astronomical observability data."""

        params = {
            "lat": request.latitude,
            "lon": request.longitude,
            "date": request.time.astimezone(
                timezone.utc
            ).isoformat(),
            "window": "24h",
            "step_min": 15,
            "min_alt": 20,
        }

        if request.object_id is not None:
            params["object"] = request.object_id.value

        else:
            params["ra"] = request.ra_deg
            params["dec"] = request.dec_deg

        try:
            response = httpx.get(
                f"{self.base_url}/ephemeris",
                params=params,
                timeout=self.timeout,
            )

            response.raise_for_status()

        except httpx.TimeoutException as exc:
            raise SpaceCatalogError(
                "The astronomical data request timed out.",
                status_code=504,
            ) from exc

        except httpx.ConnectError as exc:
            raise SpaceCatalogError(
                "The astronomical data service is unavailable.",
                status_code=503,
            ) from exc

        except httpx.HTTPStatusError as exc:
            status_code = exc.response.status_code

            if status_code in (400, 422):
                raise SpaceCatalogError(
                    "The requested astronomical analysis is not supported.",
                    status_code=400,
                ) from exc

            if status_code == 404:
                raise SpaceCatalogError(
                    "Astronomical data is not available for the selected target.",
                    status_code=404,
                ) from exc

            if status_code in (429, 503):
                raise SpaceCatalogError(
                    "The astronomical data service is temporarily unavailable.",
                    status_code=503,
                ) from exc

            raise SpaceCatalogError(
                "Failed to retrieve astronomical data."
            ) from exc

        except httpx.HTTPError as exc:
            raise SpaceCatalogError(
                "Communication with the astronomical data service failed."
            ) from exc

        try:
            data = EphemerisResponse.model_validate(
                response.json()
            )

        except ValueError as exc:
            raise SpaceCatalogError(
                "Invalid response from the astronomical data service."
            ) from exc

        if not data.window.start <= request.time <= data.window.end:
            raise SpaceCatalogError(
                "Astronomical data does not cover the selected time."
            )

        return data