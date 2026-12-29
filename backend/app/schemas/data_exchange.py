"""Schemas for XML and JSON observation plan exports."""

from enum import StrEnum
from typing import Literal

from pydantic import (
    AwareDatetime,
    BaseModel,
    Field,
)

from app.schemas.plans import (
    ObservationPlanLocation,
    ObservationPlanStatus,
)
from app.schemas.observation_conditions import TimeRangeInput


MAX_PLANS_PER_DOCUMENT = 500


class DataFormat(StrEnum):
    XML = "xml"
    JSON = "json"


class EventReference(BaseModel):
    """Astronomical event information for export."""

    source: str
    external_id: str
    title: str
    start_at: AwareDatetime


class TransferPlan(BaseModel):
    """Portable representation of an observation plan."""

    event: EventReference
    title: str

    location: ObservationPlanLocation
    time_range: TimeRangeInput

    status: ObservationPlanStatus
    notes: str | None = None


class ObservationPlanDocument(BaseModel):
    """Versioned observation plan export document."""

    version: Literal[1]

    plans: list[TransferPlan] = Field(
        max_length=MAX_PLANS_PER_DOCUMENT,
    )