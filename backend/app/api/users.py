"""API endpoints for user preferences."""

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import (
    get_current_user,
    require_trusted_origin,
)
from app.models import User
from app.schemas.users import UserPreferencesData
from app.services.users import (
    get_user_preferences,
    update_user_preferences,
)


router = APIRouter(
    prefix="/users",
    tags=["Users"],
)


@router.get(
    "/me/preferences",
    response_model=UserPreferencesData,
)
def get_preferences(
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserPreferencesData:
    """Retrieve the authenticated user's preferences."""

    response.headers["Cache-Control"] = "no-store"

    return get_user_preferences(db, current_user.id)


@router.put(
    "/me/preferences",
    response_model=UserPreferencesData,
    dependencies=[Depends(require_trusted_origin)],
)
def update_preferences(
    data: UserPreferencesData,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserPreferencesData:
    """Create or replace the authenticated user's preferences."""

    response.headers["Cache-Control"] = "no-store"

    return update_user_preferences(
        db,
        current_user.id,
        data,
    )