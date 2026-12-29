"""Schemas for tourism statistics and destination analysis."""

from pydantic import BaseModel, Field

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator


# Statistical models

class MonthlyOvernights(BaseModel):
    month: int = Field(ge=1, le=12)
    month_name: str
    overnights: float | None = Field(ge=0)


class MonthlyComparison(BaseModel):
    month: int = Field(ge=1, le=12)
    month_name: str
    first_overnights: float | None = Field(ge=0)
    second_overnights: float | None = Field(ge=0)


class ExtremeMonth(BaseModel):
    month: str
    overnights: int = Field(ge=0)


class AnnualTrend(BaseModel):
    year: int
    total_overnights: float | None = Field(ge=0)
    available_months: int = Field(ge=0, le=12)
    complete_year: bool


# Tourism analytics responses

class MunicipalitiesResponse(BaseModel):
    municipalities: list[str]


class AvailableYearsResponse(BaseModel):
    municipality: str
    years: list[int]


class MonthlyOvernightsResponse(BaseModel):
    municipality: str
    year: int
    months: list[MonthlyOvernights]


class MunicipalityComparisonResponse(BaseModel):
    first: str
    second: str
    year: int
    months: list[MonthlyComparison]


class ExtremeMonthsResponse(BaseModel):
    municipality: str
    year: int
    most_visited: ExtremeMonth
    least_visited: ExtremeMonth


class AnnualTrendsResponse(BaseModel):
    municipality: str
    years: list[AnnualTrend]


# Destination analysis models

class MunicipalityInfo(BaseModel):
    code: str
    name: str


class DestinationTourismData(BaseModel):
    year: int
    available_years: list[int]
    monthly_overnights: list[MonthlyOvernights]
    extreme_months: ExtremeMonthsResponse
    annual_trends: list[AnnualTrend]


class DestinationResponse(BaseModel):
    municipality: MunicipalityInfo
    tourism_data: DestinationTourismData


class DestinationRequest(BaseModel):
    location_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class DestinationAcceptedResponse(BaseModel):
    request_id: UUID
    status: Literal["accepted"]


class DestinationResult(BaseModel):
    request_id: UUID

    status: Literal[
        "success",
        "not_supported",
        "no_data",
        "error",
        "timeout",
    ]

    event_type: Literal["destination.completed"] | None = None

    municipality: MunicipalityInfo | None = None
    tourism_data: DestinationTourismData | None = None

    message: str | None = None

    @model_validator(mode="after")
    def validate_result(self) -> "DestinationResult":
        if self.status == "success":
            if self.municipality is None or self.tourism_data is None:
                raise ValueError(
                    "Successful results must contain tourism data "
                    "and municipality information."
                )

        elif not self.message:
            raise ValueError(
                "Unsuccessful results must contain a message."
            )

        return self