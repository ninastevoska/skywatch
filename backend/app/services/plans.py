"""Service operations for astronomical observation plans."""

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.astronomical_event import AstronomicalEvent
from app.models.observation_plan import ObservationPlan
from app.schemas.locations import Coordinates

from app.schemas.plans import (
    ObservationPlanData,
    ObservationPlanLocation,
    ObservationPlanStatus,
    ObservationPlanResponse,
    ObservationPlanListResponse,
)


class PlanNotFoundError(Exception):
    """The requested observation plan does not exist."""


class PlanEventNotFoundError(Exception):
    """The astronomical event does not exist."""


def validate_event(
    db: Session,
    event_id: UUID,
) -> None:
    """Verify that the selected event exists."""

    if db.get(AstronomicalEvent, event_id) is None:
        raise PlanEventNotFoundError(
            "Astronomical event not found."
        )


def get_user_plan(
    db: Session,
    user_id: UUID,
    plan_id: UUID,
) -> ObservationPlan:
    """Retrieve an observation plan owned by the user."""

    statement = select(ObservationPlan).where(
        ObservationPlan.id == plan_id,
        ObservationPlan.user_id == user_id,
    )

    plan = db.scalar(statement)

    if plan is None:
        raise PlanNotFoundError(
            "Observation plan not found."
        )

    return plan


def apply_plan_data(
    plan: ObservationPlan,
    data: ObservationPlanData,
) -> None:
    """Assign validated input data to an observation plan."""

    plan.event_id = data.event_id
    plan.title = data.title

    plan.location_name = data.location.name
    plan.latitude = data.location.coordinates.latitude
    plan.longitude = data.location.coordinates.longitude

    plan.planned_start = data.planned_start
    plan.planned_end = data.planned_end

    plan.status = data.status.value
    plan.notes = data.notes


def to_plan_response(
    plan: ObservationPlan,
) -> ObservationPlanResponse:
    """Convert a database record into an API response."""

    return ObservationPlanResponse(
        id=plan.id,
        plan=ObservationPlanData(
            event_id=plan.event_id,
            title=plan.title,
            location=ObservationPlanLocation(
                name=plan.location_name,
                coordinates=Coordinates(
                    latitude=plan.latitude,
                    longitude=plan.longitude,
                ),
            ),
            planned_start=plan.planned_start,
            planned_end=plan.planned_end,
            status=plan.status,
            notes=plan.notes,
        ),
        created_at=plan.created_at,
        updated_at=plan.updated_at,
    )


def create_plan(
    db: Session,
    user_id: UUID,
    data: ObservationPlanData,
) -> ObservationPlanResponse:
    """Create an observation plan for the user."""

    validate_event(db, data.event_id)

    plan = ObservationPlan(user_id=user_id)

    apply_plan_data(plan, data)

    db.add(plan)
    db.commit()
    db.refresh(plan)

    return to_plan_response(plan)


def get_plans(
    db: Session,
    user_id: UUID,
    status: ObservationPlanStatus | None = None,
    limit: int = 100,
    offset: int = 0,
) -> ObservationPlanListResponse:
    """Retrieve and filter the user's observation plans."""

    filters = [
        ObservationPlan.user_id == user_id,
    ]

    if status is not None:
        filters.append(
            ObservationPlan.status == status.value
        )

    total = db.scalar(
        select(func.count())
        .select_from(ObservationPlan)
        .where(*filters)
    ) or 0

    statement = (
        select(ObservationPlan)
        .where(*filters)
        .order_by(
            ObservationPlan.created_at.desc(),
            ObservationPlan.id,
        )
        .limit(limit)
        .offset(offset)
    )

    plans = db.scalars(statement).all()

    return ObservationPlanListResponse(
        total=total,
        plans=[
            to_plan_response(plan)
            for plan in plans
        ],
    )


def get_plan(
    db: Session,
    user_id: UUID,
    plan_id: UUID,
) -> ObservationPlanResponse:
    """Retrieve the details of an observation plan."""

    plan = get_user_plan(db, user_id, plan_id)

    return to_plan_response(plan)


def update_plan(
    db: Session,
    user_id: UUID,
    plan_id: UUID,
    data: ObservationPlanData,
) -> ObservationPlanResponse:
    """Update an existing observation plan."""

    plan = get_user_plan(db, user_id, plan_id)

    validate_event(db, data.event_id)

    apply_plan_data(plan, data)

    db.commit()
    db.refresh(plan)

    return to_plan_response(plan)


def delete_plan(
    db: Session,
    user_id: UUID,
    plan_id: UUID,
) -> None:
    """Delete an observation plan."""

    plan = get_user_plan(db, user_id, plan_id)

    db.delete(plan)
    db.commit()