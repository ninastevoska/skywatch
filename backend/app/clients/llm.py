"""REST client for the LLM Observation Planner service."""

from typing import Any, TypeVar

import httpx
from pydantic import BaseModel

from app.config import get_settings

from app.schemas.astronomical_events import EventResponse
from app.schemas.observation_conditions import ConditionsResponse

from app.schemas.ai import (
    AIObservationPreferences,
    EventFactsInput,
    EquipmentRecommendationInput,
    ObservationGuideInput,
    EventFactsResponse,
    EquipmentRecommendationResponse,
    ObservationGuideResponse,
)


ResponseModel = TypeVar("ResponseModel", bound=BaseModel)


class LLMServiceError(Exception):
    """Error received while communicating with the LLM service."""

    def __init__(self, status_code: int, message: str):
        self.status_code = status_code
        super().__init__(message)


class LLMClient:
    """Communicate with the LLM Observation Planner."""

    def __init__(self):
        settings = get_settings()

        self.base_url = settings.llm_base_url
        self.timeout = settings.llm_timeout_seconds

    @staticmethod
    def _event_payload(
        event: EventResponse,
    ) -> dict[str, Any]:
        """Convert a central event into the LLM event format."""

        circumstances = event.event_data.get(
            "circumstances",
            {},
        )

        if not isinstance(circumstances, dict):
            circumstances = {}

        return {
            "id": event.external_id,
            "title": event.title,
            "kind": event.event_type,
            "time": event.start_at.isoformat(),
            "description": event.description,
            "circumstances": circumstances,
        }

    @staticmethod
    def _preferences_payload(
        preferences: AIObservationPreferences,
    ) -> dict[str, Any]:
        """Convert user preferences into the LLM format."""

        return {
            "experience": preferences.experience_level.value,
            "available_equipment": [
                item.value
                for item in preferences.equipment
            ],
            "observation_mode": preferences.observation_mode.value,
        }

    async def generate_facts(
        self,
        event: EventResponse,
        data: EventFactsInput,
    ) -> EventFactsResponse:
        """Generate an astronomical event explanation."""

        preferences = {
            "feature": "facts",
            "explanation_level": data.explanation_level,
            "interest": data.interest,
        }

        return await self._generate(
            event=event,
            preferences=preferences,
            response_model=EventFactsResponse,
        )

    async def recommend_equipment(
        self,
        event: EventResponse,
        data: EquipmentRecommendationInput,
    ) -> EquipmentRecommendationResponse:
        """Generate personalized equipment recommendations."""

        preferences = {
            "feature": "equipment",
            **self._preferences_payload(data.preferences),
        }

        return await self._generate(
            event=event,
            preferences=preferences,
            response_model=EquipmentRecommendationResponse,
        )

    async def generate_guide(
        self,
        event: EventResponse,
        data: ObservationGuideInput,
        weather: ConditionsResponse | None = None,
    ) -> ObservationGuideResponse:
        """Generate a contextual observation guide."""

        weather_data = None

        if weather is not None:
            weather_data = {
                "time": weather.weather.time.isoformat(),
                "score": weather.score,
                "rating": weather.rating,
                "reasons": weather.reasons,
            }

        preferences = {
            "feature": "plan",
            **self._preferences_payload(data.preferences),
            "observation": {
                "location": data.location.model_dump(mode="json"),
                "planned_start": (
                    data.time_range.start_time.isoformat()
                ),
                "planned_end": (
                    data.time_range.end_time.isoformat()
                ),
                "weather": weather_data,
            },
        }

        return await self._generate(
            event=event,
            preferences=preferences,
            response_model=ObservationGuideResponse,
        )

    async def _generate(
        self,
        event: EventResponse,
        preferences: dict[str, Any],
        response_model: type[ResponseModel],
    ) -> ResponseModel:
        """Send a recommendation request and validate its response."""

        payload = {
            "event": self._event_payload(event),
            "preferences": preferences,
        }

        try:
            async with httpx.AsyncClient(
                base_url=self.base_url,
                timeout=self.timeout,
            ) as client:

                response = await client.post(
                    "/api/recommendations",
                    json=payload,
                )

                response.raise_for_status()

                data = response.json()

                if not isinstance(data, dict):
                    raise ValueError(
                        "Invalid recommendation response."
                    )

                if data.get("feature") != preferences["feature"]:
                    raise ValueError(
                        "Unexpected recommendation feature."
                    )

                return response_model.model_validate(
                    data["result"]
                )

        except httpx.TimeoutException as exc:
            raise LLMServiceError(
                504,
                "The AI recommendation request timed out.",
            ) from exc

        except httpx.ConnectError as exc:
            raise LLMServiceError(
                503,
                "The AI recommendation service is unavailable.",
            ) from exc

        except httpx.HTTPStatusError as exc:
            status_code = exc.response.status_code

            if status_code == 504:
                raise LLMServiceError(
                    504,
                    "The AI recommendation request timed out.",
                ) from exc

            if status_code in (429, 503):
                raise LLMServiceError(
                    503,
                    "The AI recommendation service is unavailable.",
                ) from exc

            raise LLMServiceError(
                502,
                "The AI recommendation service returned an error.",
            ) from exc

        except httpx.RequestError as exc:
            raise LLMServiceError(
                502,
                "Communication with the AI service failed.",
            ) from exc

        except (ValueError, KeyError, TypeError) as exc:
            raise LLMServiceError(
                502,
                "Invalid response from the AI recommendation service.",
            ) from exc