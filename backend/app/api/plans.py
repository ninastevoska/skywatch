"""API endpoints for astronomical observation plans."""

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

from app.schemas.plans import (
    ObservationPlanData,
    ObservationPlanStatus,
    ObservationPlanResponse,
    ObservationPlanListResponse,
)

from app.services import plans


router = APIRouter(
    prefix="/plans",
    tags=["Observation Plans"],
)


@router.post(
    "",
    response_model=ObservationPlanResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_trusted_origin)],
)
def create_plan(
    data: ObservationPlanData,
    response: Response,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ObservationPlanResponse:
    """Create a new observation plan."""

    response.headers["Cache-Control"] = "no-store"

    try:
        return plans.create_plan(db, user.id, data)

    except plans.PlanEventNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.get(
    "",
    response_model=ObservationPlanListResponse,
)
def get_plans(
    response: Response,
    plan_status: ObservationPlanStatus | None = Query(
        default=None,
        alias="status",
    ),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ObservationPlanListResponse:
    """Retrieve and filter the user's observation plans."""

    response.headers["Cache-Control"] = "no-store"

    return plans.get_plans(
        db=db,
        user_id=user.id,
        status=plan_status,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{plan_id}",
    response_model=ObservationPlanResponse,
)
def get_plan(
    plan_id: UUID,
    response: Response,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ObservationPlanResponse:
    """Retrieve the details of an observation plan."""

    response.headers["Cache-Control"] = "no-store"

    try:
        return plans.get_plan(db, user.id, plan_id)

    except plans.PlanNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.put(
    "/{plan_id}",
    response_model=ObservationPlanResponse,
    dependencies=[Depends(require_trusted_origin)],
)
def update_plan(
    plan_id: UUID,
    data: ObservationPlanData,
    response: Response,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ObservationPlanResponse:
    """Update an existing observation plan."""

    response.headers["Cache-Control"] = "no-store"

    try:
        return plans.update_plan(
            db,
            user.id,
            plan_id,
            data,
        )

    except (
        plans.PlanNotFoundError,
        plans.PlanEventNotFoundError,
    ) as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.delete(
    "/{plan_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_trusted_origin)],
)
def delete_plan(
    plan_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Response:
    """Delete an observation plan."""

    try:
        plans.delete_plan(db, user.id, plan_id)

    except plans.PlanNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    return Response(
        status_code=status.HTTP_204_NO_CONTENT,
        headers={"Cache-Control": "no-store"},
    )