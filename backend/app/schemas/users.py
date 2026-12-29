"""Schemas for user observation and travel preferences."""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.locations import Coordinates, TransportMode


class ExperienceLevel(StrEnum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class Equipment(StrEnum):
    BINOCULARS = "binoculars"
    TELESCOPE = "telescope"
    CAMERA = "camera"
    TRIPOD = "tripod"


MAX_TRAVEL_MINUTES = {
    TransportMode.CAR: 60,
    TransportMode.BICYCLE: 300,
    TransportMode.WALKING: 1200,
}


class PreferredLocation(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    name: str = Field(min_length=1, max_length=255)
    coordinates: Coordinates


class UserPreferencesData(BaseModel):
    model_config = ConfigDict(extra="forbid")

    location: PreferredLocation | None = None

    transport_mode: TransportMode | None = None

    max_travel_minutes: int | None = Field(
        default=None,
        gt=0,
        le=1200,
    )

    experience_level: ExperienceLevel | None = None

    equipment: list[Equipment] = Field(
        default_factory=list,
        max_length=4,
    )

    @model_validator(mode="after")
    def validate_preferences(self) -> "UserPreferencesData":

        if self.max_travel_minutes is not None:

            if self.transport_mode is None:
                raise ValueError(
                    "Transport mode is required when "
                    "maximum travel time is specified."
                )

            max_minutes = MAX_TRAVEL_MINUTES[self.transport_mode]

            if self.max_travel_minutes > max_minutes:
                raise ValueError(
                    f"Maximum travel time for "
                    f"{self.transport_mode} is {max_minutes} minutes."
                )

        if len(self.equipment) != len(set(self.equipment)):
            raise ValueError("Equipment items must be unique.")

        return self