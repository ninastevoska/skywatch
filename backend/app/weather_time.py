"""Time utilities for hourly weather forecasts."""

from datetime import datetime, timezone


def floor_to_utc_hour(value: datetime) -> datetime:
    """Convert a timezone-aware timestamp to the start of its UTC hour."""

    return value.astimezone(timezone.utc).replace(
        minute=0,
        second=0,
        microsecond=0,
    )