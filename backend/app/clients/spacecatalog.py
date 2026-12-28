"""REST client for the SpaceCatalog API."""

from datetime import date

import httpx

from app.config import get_settings
from app.schemas.astronomical_events import SpaceCatalogResponse


class SpaceCatalogError(Exception):
    """Raised when SpaceCatalog data cannot be retrieved or validated."""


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