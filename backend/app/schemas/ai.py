"""Schemas for AI-assisted astronomical observations."""

from enum import StrEnum
from uuid import UUID
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)

from app.schemas.users import (
    ExperienceLevel,
    Equipment,
)

from app.schemas.observation_conditions import (
    LocationData,
    TimeRangeInput,
)


class ObservationMode(StrEnum):
    VISUAL = "visual"
    PHOTOGRAPHY = "photography"


# Request schemas

class AIObservationPreferences(BaseModel):
    """User preferences relevant to AI observation advice."""

    experience_level: ExperienceLevel

    equipment: list[Equipment] = Field(
        default_factory=list,
        max_length=4,
    )

    observation_mode: ObservationMode

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def validate_equipment(self):
        if len(self.equipment) != len(set(self.equipment)):
            raise ValueError("Equipment items must be unique.")

        return self


class EventFactsInput(BaseModel):
    """Request for an explanation of an astronomical event."""

    event_id: UUID

    explanation_level: Literal[
        "simple",
        "detailed",
    ] = "simple"

    interest: Literal[
        "science",
        "history",
        "general",
    ] = "general"

    model_config = ConfigDict(extra="forbid")


class EquipmentRecommendationInput(BaseModel):
    """Request for personalized equipment recommendations."""

    event_id: UUID
    preferences: AIObservationPreferences

    model_config = ConfigDict(extra="forbid")


class ObservationGuideInput(BaseModel):
    """Request for a practical observation guide."""

    event_id: UUID

    location: LocationData
    time_range: TimeRangeInput

    preferences: AIObservationPreferences

    model_config = ConfigDict(extra="forbid")


# Response schemas

class InterestingFact(BaseModel):
    """An interesting fact about an astronomical event."""

    title: str
    description: str


class EventFactsResponse(BaseModel):
    """AI-generated astronomical explanation."""

    event_name: str
    warning: str | None = None

    explanation: str

    facts: list[InterestingFact] = Field(
        min_length=1,
    )


class EquipmentItem(BaseModel):
    """A recommended item of observation equipment."""

    name: str
    reason: str


class EquipmentRecommendationResponse(BaseModel):
    """Personalized AI equipment recommendations."""

    event_name: str
    warning: str | None = None

    equipment: list[EquipmentItem] = Field(
        min_length=1,
    )

    general_advice: str


class ObservationStep(BaseModel):
    """A step in an observation guide."""

    step: int = Field(ge=1)
    title: str
    description: str


class ObservationGuideResponse(BaseModel):
    """AI-generated practical observation guide."""

    event_name: str
    warning: str | None = None

    steps: list[ObservationStep] = Field(
        min_length=1,
    )

    general_advice: str