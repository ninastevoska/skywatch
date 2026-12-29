"""Schemas for astronomical observation plans."""

from enum import StrEnum
from uuid import UUID

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)

from app.schemas.locations import Coordinates


class ObservationPlanStatus(StrEnum):
    PLANNED = "planned"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class ObservationPlanLocation(BaseModel):
    """Location selected for an observation plan."""

    name: str = Field(min_length=1, max_length=255)
    coordinates: Coordinates

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )


class ObservationPlanData(BaseModel):
    """Data required to create or update an observation plan."""

    event_id: UUID

    title: str = Field(min_length=1, max_length=255)

    location: ObservationPlanLocation

    planned_start: AwareDatetime
    planned_end: AwareDatetime

    status: ObservationPlanStatus = ObservationPlanStatus.PLANNED

    notes: str | None = Field(
        default=None,
        max_length=5000,
    )

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    @model_validator(mode="after")
    def validate_time_range(self):
        """Ensure the observation time interval is valid."""

        if self.planned_end <= self.planned_start:
            raise ValueError(
                "The planned end must be after the planned start."
            )

        return self


class ObservationPlanResponse(BaseModel):
    """An observation plan returned by the SkyWatch API."""

    id: UUID
    plan: ObservationPlanData
    created_at: AwareDatetime
    updated_at: AwareDatetime


class ObservationPlanListResponse(BaseModel):
    """Paginated list of observation plans."""

    total: int = Field(ge=0)
    plans: list[ObservationPlanResponse]