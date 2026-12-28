"""Business logic for astronomical news synchronization."""

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.clients.news_parser import NewsParserClient, NewsParserError
from app.models import NewsArticle
from app.schemas.news import ScrapedNewsArticle


def save_articles(
    db: Session,
    articles: list[ScrapedNewsArticle],
) -> dict[str, int]:
    """Insert new articles and update existing articles."""

    article_urls = [
        str(article.article_url) for article in articles
    ]

    if len(article_urls) != len(set(article_urls)):
        raise NewsParserError(
            "Duplicate article URLs in the parser output."
        )

    inserted = 0
    updated = 0
    now = datetime.now(timezone.utc)

    try:
        existing_articles = db.scalars(
            select(NewsArticle).where(
                NewsArticle.source_url.in_(article_urls)
            )
        ).all()

        existing_by_url = {
            article.source_url: article
            for article in existing_articles
        }

        for article in articles:
            source_url = str(article.article_url)
            record = existing_by_url.get(source_url)

            if record is None:
                record = NewsArticle(source_url=source_url)
                db.add(record)
                inserted += 1
            else:
                updated += 1

            record.title = article.title
            record.summary = article.summary
            record.source = article.source
            record.published_at = article.published_at
            record.synced_at = now

            if article.image_url is not None:
                record.image_url = str(article.image_url)
            else:
                record.image_url = None

        db.commit()

    except SQLAlchemyError:
        db.rollback()
        raise

    return {
        "fetched": len(articles),
        "inserted": inserted,
        "updated": updated,
    }


def sync_news_articles(db: Session) -> dict[str, int]:
    """Retrieve and synchronize astronomy news."""

    client = NewsParserClient()
    articles = client.get_articles()

    return save_articles(db, articles)