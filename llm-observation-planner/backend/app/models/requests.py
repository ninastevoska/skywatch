from enum import Enum
from typing import Annotated, Literal, Union

from pydantic import (
    AwareDatetime,
    BaseModel,
    Field,
    model_validator,
)

from app.models.event import AstronomicalEvent


class AIFeature(str, Enum):
    LOCATIONS = "locations"
    EQUIPMENT = "equipment"
    PLAN = "plan"
    FACTS = "facts"


class ExperienceLevel(str, Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    EXPERIENCED = "experienced"
    ADVANCED = "advanced"


class ObservationMode(str, Enum):
    VISUAL = "visual"
    PHOTOGRAPHY = "photography"


class TransportMode(str, Enum):
    CAR = "car"
    BICYCLE = "bicycle"
    WALKING = "walking"


class Equipment(str, Enum):
    BINOCULARS = "binoculars"
    TELESCOPE = "telescope"
    CAMERA = "camera"
    TRIPOD = "tripod"


class ObservationLocation(BaseModel):
    """Selected geographic observation location."""

    name: str = Field(min_length=1, max_length=255)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class WeatherAssessment(BaseModel):
    """Weather assessment received from Observation Conditions."""

    time: AwareDatetime
    score: float = Field(ge=0, le=100)
    rating: str = Field(min_length=1, max_length=50)
    reasons: list[str]


class ObservationContext(BaseModel):
    """Location, time interval and available weather assessment."""

    location: ObservationLocation
    planned_start: AwareDatetime
    planned_end: AwareDatetime

    weather: WeatherAssessment | None = None

    @model_validator(mode="after")
    def validate_time_range(self):
        if self.planned_end <= self.planned_start:
            raise ValueError(
                "The planned end must be after the planned start."
            )

        return self


class LocationPreferences(BaseModel):
    feature: Literal["locations"] = "locations"

    origin: str = Field(min_length=2, max_length=150)
    max_distance_km: int = Field(ge=1, le=500)
    transport: TransportMode
    priority: Literal[
        "dark_sky",
        "easy_access",
        "open_horizon",
    ]


class EquipmentPreferences(BaseModel):
    feature: Literal["equipment"] = "equipment"

    experience: ExperienceLevel

    available_equipment: Literal[
        "none",
        "binoculars",
        "telescope",
    ] | list[Equipment]

    observation_mode: ObservationMode


class PlanPreferences(BaseModel):
    feature: Literal["plan"] = "plan"

    experience: ExperienceLevel
    observation_mode: ObservationMode

    origin: str | None = Field(
        default=None,
        min_length=2,
        max_length=150,
    )

    duration: Literal[
        "under_1_hour",
        "1_to_3_hours",
        "over_3_hours",
    ] | None = None

    observation: ObservationContext | None = None

    available_equipment: list[Equipment] | None = None

    @model_validator(mode="after")
    def validate_context(self):
        if self.observation is None:
            if self.origin is None or self.duration is None:
                raise ValueError(
                    "Provide an observation context or "
                    "both origin and duration."
                )

        return self


class FactsPreferences(BaseModel):
    feature: Literal["facts"] = "facts"

    explanation_level: Literal["simple", "detailed"]
    interest: Literal[
        "science",
        "history",
        "general",
    ]


Preferences = Annotated[
    Union[
        LocationPreferences,
        EquipmentPreferences,
        PlanPreferences,
        FactsPreferences,
    ],
    Field(discriminator="feature"),
]


class RecommendationRequest(BaseModel):
    event: AstronomicalEvent
    preferences: Preferences