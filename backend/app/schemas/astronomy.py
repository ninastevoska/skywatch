"""Schemas for astronomical object observability."""

from enum import StrEnum

from pydantic import (
    AwareDatetime,
    BaseModel,
    Field,
    model_validator,
)


class ObservationTarget(StrEnum):
    """Supported solar system observation targets."""

    SUN = "sun"
    MOON = "moon"
    MERCURY = "mercury"
    VENUS = "venus"
    MARS = "mars"
    JUPITER = "jupiter"
    SATURN = "saturn"
    URANUS = "uranus"
    NEPTUNE = "neptune"


class EphemerisRequest(BaseModel):
    """Request for astronomical observability data."""

    object_id: ObservationTarget | None = None

    ra_deg: float | None = Field(
        default=None, ge=0, le=360
    )

    dec_deg: float | None = Field(
        default=None, ge=-90, le=90
    )

    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)

    time: AwareDatetime

    @model_validator(mode="after")
    def validate_target(self):

        if self.object_id is not None:
            if self.ra_deg is not None or self.dec_deg is not None:
                raise ValueError(
                    "Provide an object or equatorial coordinates, "
                    "not both."
                )

        elif self.ra_deg is None or self.dec_deg is None:
            raise ValueError(
                "Provide an object or both equatorial coordinates."
            )

        return self


class TargetSource(BaseModel):
    """Data provenance and licensing information."""

    id: str
    name: str

    url: str | None = None
    license: str | None = None
    attribution: str | None = None
    commercial_use: str | None = None


class EphemerisTarget(BaseModel):
    """Astronomical object or position."""

    kind: str
    name: str

    slug: str | None = None
    category: str | None = None

    ra_deg: float | None = None
    dec_deg: float | None = None

    source: TargetSource | None = None


class EphemerisObserver(BaseModel):
    """Geographic position of the observer."""

    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)

    elevation_m: float


class EphemerisWindow(BaseModel):
    """Time interval covered by the astronomical analysis."""

    start: AwareDatetime
    end: AwareDatetime

    hours: float = Field(ge=0)
    span: str


class TargetEvents(BaseModel):
    """Rise, transit and set information."""

    rise: AwareDatetime | None = None
    set: AwareDatetime | None = None
    transit: AwareDatetime | None = None

    transit_altitude_deg: float | None = Field(
        default=None, ge=-90, le=90
    )

    circumpolar: bool
    never_rises: bool


class ObservationWindow(BaseModel):
    """Astronomically favorable observation period."""

    start: AwareDatetime
    end: AwareDatetime

    hours: float = Field(ge=0)


class BestObservationTime(BaseModel):
    """Astronomically favorable observation time."""

    time: AwareDatetime

    altitude_deg: float = Field(ge=-90, le=90)


class TargetObservability(BaseModel):
    """Observability using the provider's darkness criterion."""

    min_altitude_deg: float = Field(ge=-90, le=90)

    hours_above_min_alt: float = Field(ge=0)
    hours_observable: float = Field(ge=0)

    windows: list[ObservationWindow]

    best: BestObservationTime | None = None


class EphemerisTrackPoint(BaseModel):
    """Sampled astronomical position."""

    time: AwareDatetime

    altitude_deg: float = Field(ge=-90, le=90)
    azimuth_deg: float = Field(ge=0, le=360)

    direction: str

    sun_altitude_deg: float = Field(ge=-90, le=90)

    sky: str


class EphemerisResponse(BaseModel):
    """Validated response from the ephemeris service."""

    target: EphemerisTarget
    observer: EphemerisObserver

    window: EphemerisWindow
    events: TargetEvents

    observability: TargetObservability

    track: list[EphemerisTrackPoint] = Field(min_length=1)

    attribution: str