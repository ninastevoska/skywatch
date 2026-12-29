"""Export operations for user observation plans."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.astronomical_event import AstronomicalEvent
from app.models.observation_plan import ObservationPlan

from app.schemas.observation_conditions import TimeRangeInput

from app.schemas.data_exchange import (
    MAX_PLANS_PER_DOCUMENT,
    EventReference,
    TransferPlan,
    ObservationPlanDocument,
)

from app.services.plans import (
    PlanNotFoundError,
    to_plan_response,
)


class ExportLimitError(Exception):
    """The number of plans exceeds the export limit."""


def to_transfer_plan(
    plan: ObservationPlan,
    event: AstronomicalEvent,
) -> TransferPlan:
    """Convert a database plan into an export representation."""

    data = to_plan_response(plan).plan

    return TransferPlan(
        event=EventReference(
            source=event.source,
            external_id=event.external_id,
            title=event.title,
            start_at=event.start_at,
        ),
        title=data.title,
        location=data.location,
        time_range=TimeRangeInput(
            start_time=data.planned_start,
            end_time=data.planned_end,
        ),
        status=data.status,
        notes=data.notes,
    )


def export_plans(
    db: Session,
    user_id: UUID,
    plan_id: UUID | None = None,
) -> ObservationPlanDocument:
    """Prepare the user's observation plans for export."""

    statement = (
        select(ObservationPlan, AstronomicalEvent)
        .join(
            AstronomicalEvent,
            ObservationPlan.event_id == AstronomicalEvent.id,
        )
        .where(
            ObservationPlan.user_id == user_id
        )
    )

    if plan_id is not None:
        statement = statement.where(
            ObservationPlan.id == plan_id
        )

    statement = (
        statement
        .order_by(
            ObservationPlan.created_at.desc(),
            ObservationPlan.id,
        )
        .limit(MAX_PLANS_PER_DOCUMENT + 1)
    )

    rows = db.execute(statement).all()

    if plan_id is not None and not rows:
        raise PlanNotFoundError(
            "Observation plan not found."
        )

    if len(rows) > MAX_PLANS_PER_DOCUMENT:
        raise ExportLimitError(
            "Too many plans to export in one document."
        )

    return ObservationPlanDocument(
        version=1,
        plans=[
            to_transfer_plan(plan, event)
            for plan, event in rows
        ],
    )