"""Schemas for weather forecasts and observation conditions."""

from pydantic import (
    AwareDatetime,
    BaseModel,
    Field,
    model_validator,
)
from app.weather_time import floor_to_utc_hour


class LocationData(BaseModel):
    """Geographic location."""

    name: str = Field(min_length=1, max_length=150)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class TimeRangeInput(BaseModel):
    """Time interval for weather forecasts and comparisons."""

    start_time: AwareDatetime
    end_time: AwareDatetime

    @model_validator(mode="after")
    def validate_time_range(self):
        if self.start_time >= self.end_time:
            raise ValueError(
                "Start time must be before end time."
            )

        return self

class WeatherTimeRangeInput(TimeRangeInput):
    """Time interval aligned to full UTC weather forecast hours."""

    @model_validator(mode="after")
    def validate_hour_alignment(self):

        for value in (self.start_time, self.end_time):

            if value != floor_to_utc_hour(value):
                raise ValueError(
                    "Weather time intervals must be aligned "
                    "to full UTC hours."
                )

        return self

class ForecastInput(BaseModel):
    """Request for a weather forecast or observation windows."""

    location: LocationData
    time_range: WeatherTimeRangeInput


class ConditionsInput(BaseModel):
    """Request for observation conditions at a selected time."""

    location: LocationData
    time: AwareDatetime


class ComparisonInput(BaseModel):
    """Request for comparing observation conditions at multiple locations."""

    locations: list[LocationData] = Field(
        min_length=2,
        max_length=10,
    )

    time_range: WeatherTimeRangeInput


class HourlyWeatherResponse(BaseModel):
    """Weather forecast for an individual hour."""

    time: AwareDatetime
    cloud_cover: float
    precipitation_probability: float
    precipitation: float
    wind_speed: float


class WeatherForecastResponse(BaseModel):
    """Hourly weather forecasts for a location."""

    location: LocationData
    hourly: list[HourlyWeatherResponse]


class ConditionsResponse(BaseModel):
    """Weather suitability assessment for astronomical observation."""

    location: LocationData
    time: AwareDatetime
    score: float = Field(ge=0, le=100)
    rating: str
    reasons: list[str]
    weather: HourlyWeatherResponse


class ObservationWindowResponse(BaseModel):
    """A suitable time interval for astronomical observation."""

    start_time: AwareDatetime
    end_time: AwareDatetime
    average_score: float = Field(ge=0, le=100)
    rating: str
    is_recommended: bool


class ObservationWindowsResponse(BaseModel):
    """Observation windows for a selected location."""

    location: LocationData
    windows: list[ObservationWindowResponse]


class LocationComparisonResponse(BaseModel):
    """Weather suitability comparison result for one location."""

    location: LocationData
    score: float | None = Field(default=None, ge=0, le=100)
    rating: str | None = None
    reasons: list[str] = Field(default_factory=list)
    best_time: AwareDatetime | None = None
    error: str | None = None