"""Business logic for user observation preferences."""

from uuid import UUID

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import UserPreferences
from app.schemas.locations import Coordinates
from app.schemas.users import (
    PreferredLocation,
    UserPreferencesData,
)


def get_user_preferences(
    db: Session,
    user_id: UUID,
) -> UserPreferencesData:
    """Retrieve observation preferences for a user."""

    preferences = db.get(UserPreferences, user_id)

    if preferences is None:
        return UserPreferencesData()

    location = None

    if (
        preferences.location_name is not None
        and preferences.latitude is not None
        and preferences.longitude is not None
    ):
        location = PreferredLocation(
            name=preferences.location_name,
            coordinates=Coordinates(
                latitude=preferences.latitude,
                longitude=preferences.longitude,
            ),
        )

    return UserPreferencesData.model_validate({
        "location": location,
        "transport_mode": preferences.transport_mode,
        "max_travel_minutes": preferences.max_travel_minutes,
        "experience_level": preferences.experience_level,
        "equipment": preferences.equipment,
    })


def update_user_preferences(
    db: Session,
    user_id: UUID,
    data: UserPreferencesData,
) -> UserPreferencesData:
    """Create or replace observation preferences for a user."""

    location = data.location

    values = {
        "location_name": location.name if location else None,

        "latitude": (
            location.coordinates.latitude
            if location else None
        ),

        "longitude": (
            location.coordinates.longitude
            if location else None
        ),

        "transport_mode": (
            data.transport_mode.value
            if data.transport_mode is not None
            else None
        ),

        "max_travel_minutes": data.max_travel_minutes,

        "experience_level": (
            data.experience_level.value
            if data.experience_level is not None
            else None
        ),

        "equipment": [
            item.value for item in data.equipment
        ],
    }

    statement = insert(UserPreferences).values(
        user_id=user_id,
        **values,
    )

    statement = statement.on_conflict_do_update(
        index_elements=[UserPreferences.user_id],
        set_=values,
    )

    db.execute(statement)
    db.commit()

    return data