"""API endpoints for astronomical news."""

from datetime import date, datetime, time, timezone
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import NewsArticle
from app.schemas.news import NewsArticleResponse, NewsListResponse


router = APIRouter(
    prefix="/news",
    tags=["Astronomy News"],
)


@router.get("", response_model=NewsListResponse)
def get_news(
    from_date: date | None = None,
    to_date: date | None = None,
    search: str | None = Query(default=None, max_length=100),
    sort: Literal["newest", "oldest"] = "newest",
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> NewsListResponse:
    """Retrieve, search and filter astronomy news."""

    if from_date and to_date and from_date >= to_date:
        raise HTTPException(
            status_code=400,
            detail="from_date must be earlier than to_date.",
        )

    filters = []

    if from_date is not None:
        start = datetime.combine(
            from_date, time.min, tzinfo=timezone.utc
        )
        filters.append(NewsArticle.published_at >= start)

    if to_date is not None:
        end = datetime.combine(
            to_date, time.min, tzinfo=timezone.utc
        )
        filters.append(NewsArticle.published_at < end)

    if search:
        filters.append(
            or_(
                NewsArticle.title.icontains(search, autoescape=True),
                NewsArticle.summary.icontains(search, autoescape=True),
            )
        )

    total = db.scalar(
        select(func.count())
        .select_from(NewsArticle)
        .where(*filters)
    )

    if sort == "newest":
        order = NewsArticle.published_at.desc()
    else:
        order = NewsArticle.published_at.asc()

    articles = db.scalars(
        select(NewsArticle)
        .where(*filters)
        .order_by(order, NewsArticle.id)
        .offset(offset)
        .limit(limit)
    ).all()

    return NewsListResponse(
        total=total or 0,
        articles=[
            NewsArticleResponse.model_validate(article)
            for article in articles
        ],
    )


@router.get("/{article_id}", response_model=NewsArticleResponse)
def get_article(
    article_id: UUID,
    db: Session = Depends(get_db),
) -> NewsArticleResponse:
    """Retrieve an individual news article."""

    article = db.get(NewsArticle, article_id)

    if article is None:
        raise HTTPException(
            status_code=404,
            detail="News article not found.",
        )

    return NewsArticleResponse.model_validate(article)