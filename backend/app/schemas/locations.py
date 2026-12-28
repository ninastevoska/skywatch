"""Schemas for geographic locations, discovery and routing."""

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


# Supported options

class TransportMode(StrEnum):
    CAR = "driving-car"
    BICYCLE = "cycling-regular"
    WALKING = "foot-walking"


class RangeType(StrEnum):
    TIME = "time"
    DISTANCE = "distance"


class SortBy(StrEnum):
    DURATION = "duration"
    DISTANCE = "distance"


class LocationCategory(StrEnum):
    VIEWPOINT = "viewpoint"
    PEAK = "peak"
    SADDLE = "saddle"
    PARK = "park"
    CAMP_SITE = "camp_site"


# Location models

class Coordinates(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class Location(BaseModel):
    coordinates: Coordinates

    name: str | None = None
    country: str | None = None
    region: str | None = None
    timezone: str | None = None


class CandidateLocation(BaseModel):
    id: str

    osm_id: int = Field(gt=0)
    osm_type: int

    coordinates: Coordinates

    name: str | None = None

    categories: list[LocationCategory] = Field(min_length=1)
    osm_tags: dict[str, str] = Field(default_factory=dict)

    straight_line_distance_m: float | None = Field(
        default=None, ge=0
    )

    travel_distance_m: float | None = Field(
        default=None, ge=0
    )

    travel_duration_seconds: float | None = Field(
        default=None, ge=0
    )

    snapped_coordinates: Coordinates | None = None

    snapped_distance_m: float | None = Field(
        default=None, ge=0
    )


# Request schemas

class DiscoveryRequest(BaseModel):
    origin: Location

    transport_mode: TransportMode = TransportMode.CAR

    range_type: RangeType = RangeType.TIME
    range_value: int = Field(default=1800, gt=0)

    categories: list[LocationCategory] = Field(
        default_factory=lambda: [
            LocationCategory.VIEWPOINT,
            LocationCategory.PEAK,
            LocationCategory.SADDLE,
        ],
        min_length=1,
        max_length=5,
    )

    max_results: int = Field(default=10, ge=1, le=50)

    sort_by: SortBy = SortBy.DURATION


class RouteRequest(BaseModel):
    origin: Coordinates
    destination: Coordinates

    transport_mode: TransportMode = TransportMode.CAR


# Response schemas

class GeocodingResponse(BaseModel):
    locations: list[Location] = Field(default_factory=list)


class DiscoveryResponse(BaseModel):
    origin: Location

    transport_mode: TransportMode

    range_type: RangeType
    range_value: int = Field(gt=0)

    isochrone: dict[str, Any]

    candidates: list[CandidateLocation] = Field(
        default_factory=list
    )

    total_candidates: int = Field(ge=0)

    warnings: list[str] = Field(default_factory=list)


class RouteResponse(BaseModel):
    origin: Coordinates
    destination: Coordinates

    transport_mode: TransportMode

    distance_m: float = Field(ge=0)
    duration_seconds: float = Field(ge=0)

    geometry: dict[str, Any]

    warnings: list[str] = Field(default_factory=list)