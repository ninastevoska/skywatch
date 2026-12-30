"""API endpoint for exporting observation plans."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User
from app.schemas.data_exchange import DataFormat
from app.services.data_codec import (
    InvalidXMLDataError,
    serialize_document,
)
from app.services.data_exchange import ExportLimitError, export_plans
from app.services.plans import PlanNotFoundError


router = APIRouter(
    prefix="/data",
    tags=["Data Export"],
)


@router.get(
    "/plans/export",
    response_class=Response,
    responses={
        200: {
            "description": "Exported observation plans.",
            "content": {
                "application/xml": {},
                "application/json": {},
            },
        },
    },
)
def export_observation_plans(
    data_format: DataFormat = Query(
        default=DataFormat.JSON,
        alias="format",
    ),
    plan_id: UUID | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Export the authenticated user's observation plans."""

    try:
        document = export_plans(
            db=db,
            user_id=user.id,
            plan_id=plan_id,
        )

    except PlanNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc

    except ExportLimitError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    try:
        content = serialize_document(document, data_format)

    except InvalidXMLDataError:
        raise HTTPException(
            status_code=409,
            detail=(
                "Unable to export observation plans as XML. "
                "Please use JSON format instead."
            ),
        ) from None

    media_type = (
        "application/xml"
        if data_format == DataFormat.XML
        else "application/json"
    )

    filename = f"observation_plans.{data_format.value}"

    return Response(
        content=content,
        media_type=media_type,
        headers={
            "Content-Disposition": (
                f'attachment; filename="{filename}"'
            ),
            "Cache-Control": "no-store",
        },
    )