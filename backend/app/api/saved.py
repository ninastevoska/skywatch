"""API endpoints for saved user content."""

from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Response,
    status,
)
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import (
    get_current_user,
    require_trusted_origin,
)
from app.models import User

from app.schemas.saved import (
    SavedEventListResponse,
    SavedArticleListResponse,
    SavedLocationData,
    SavedLocationResponse,
    SavedLocationListResponse,
)

from app.services import saved


router = APIRouter(
    prefix="/users/me",
    tags=["Saved Items"],
)


# Astronomical events

@router.get(
    "/saved-events",
    response_model=SavedEventListResponse,
)
def get_saved_events(
    response: Response,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> SavedEventListResponse:
    """Retrieve the authenticated user's saved events."""

    response.headers["Cache-Control"] = "no-store"

    return saved.get_saved_events(
        db, user.id, limit, offset
    )


@router.put(
    "/saved-events/{event_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_trusted_origin)],
)
def save_event(
    event_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Response:
    """Save an astronomical event."""

    try:
        saved.save_event(db, user.id, event_id)

    except saved.SavedItemNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    return Response(
        status_code=status.HTTP_204_NO_CONTENT,
        headers={"Cache-Control": "no-store"},
    )


@router.delete(
    "/saved-events/{event_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_trusted_origin)],
)
def remove_saved_event(
    event_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Response:
    """Remove an event from saved events."""

    saved.remove_saved_event(db, user.id, event_id)

    return Response(
        status_code=status.HTTP_204_NO_CONTENT,
        headers={"Cache-Control": "no-store"},
    )


# News articles

@router.get(
    "/saved-articles",
    response_model=SavedArticleListResponse,
)
def get_saved_articles(
    response: Response,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> SavedArticleListResponse:
    """Retrieve the authenticated user's saved articles."""

    response.headers["Cache-Control"] = "no-store"

    return saved.get_saved_articles(
        db, user.id, limit, offset
    )


@router.put(
    "/saved-articles/{article_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_trusted_origin)],
)
def save_article(
    article_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Response:
    """Save a news article."""

    try:
        saved.save_article(db, user.id, article_id)

    except saved.SavedItemNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    return Response(
        status_code=status.HTTP_204_NO_CONTENT,
        headers={"Cache-Control": "no-store"},
    )


@router.delete(
    "/saved-articles/{article_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_trusted_origin)],
)
def remove_saved_article(
    article_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Response:
    """Remove an article from saved articles."""

    saved.remove_saved_article(db, user.id, article_id)

    return Response(
        status_code=status.HTTP_204_NO_CONTENT,
        headers={"Cache-Control": "no-store"},
    )


# Observation locations

@router.get(
    "/saved-locations",
    response_model=SavedLocationListResponse,
)
def get_saved_locations(
    response: Response,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> SavedLocationListResponse:
    """Retrieve the authenticated user's saved locations."""

    response.headers["Cache-Control"] = "no-store"

    return saved.get_saved_locations(
        db, user.id, limit, offset
    )


@router.post(
    "/saved-locations",
    response_model=SavedLocationResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_trusted_origin)],
)
def save_location(
    data: SavedLocationData,
    response: Response,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> SavedLocationResponse:
    """Save an observation location."""

    response.headers["Cache-Control"] = "no-store"

    try:
        return saved.save_location(db, user.id, data)

    except saved.DuplicateSavedLocationError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.delete(
    "/saved-locations/{location_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_trusted_origin)],
)
def remove_saved_location(
    location_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Response:
    """Remove a saved observation location."""

    saved.remove_saved_location(db, user.id, location_id)

    return Response(
        status_code=status.HTTP_204_NO_CONTENT,
        headers={"Cache-Control": "no-store"},
    )