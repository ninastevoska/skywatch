"""Validation schemas for astronomy news."""

from uuid import UUID

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
)


class ScrapedNewsArticle(BaseModel):
    """Article retrieved by the external news parser."""

    title: str = Field(min_length=1)
    published_at: AwareDatetime
    summary: str | None = None
    article_url: HttpUrl
    image_url: HttpUrl | None = None
    source: str = Field(min_length=1, max_length=100)


class NewsArticleResponse(BaseModel):
    """News article returned by the SkyWatch API."""

    id: UUID
    title: str
    summary: str | None
    source: str
    source_url: str
    image_url: str | None
    published_at: AwareDatetime
    synced_at: AwareDatetime

    model_config = ConfigDict(from_attributes=True)


class NewsListResponse(BaseModel):
    """Paginated list of news articles."""

    total: int
    articles: list[NewsArticleResponse]