"""Schemas for tourism statistics and destination analysis."""

from pydantic import BaseModel, Field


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