"""Client for the external Node.js astronomy news parser."""

import json
import subprocess

from pydantic import TypeAdapter

from app.config import BASE_DIR
from app.schemas.news import ScrapedNewsArticle


class NewsParserError(Exception):
    """Raised when news retrieval or validation fails."""


class NewsParserClient:
    """Run the news parser and load its results."""

    def __init__(self):
        self.parser_dir = BASE_DIR.parent / "parser"
        self.output_path = (
            self.parser_dir / "output" / "astronomy_news.json"
        )
        self.timeout = 600

    def get_articles(self) -> list[ScrapedNewsArticle]:
        """Execute the Node.js parser and retrieve validated articles."""

        try:
            subprocess.run(
                ["node", "index.js"],
                cwd=self.parser_dir,
                check=True,
                timeout=self.timeout,
                shell=False,
                capture_output=True,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            raise NewsParserError(
                "Failed to execute the news parser."
            ) from exc

        return self.read_articles()

    def read_articles(self) -> list[ScrapedNewsArticle]:
        """Read and validate the generated JSON data."""

        try:
            content = self.output_path.read_text(encoding="utf-8")
            data = json.loads(content)

            adapter = TypeAdapter(list[ScrapedNewsArticle])
            articles = adapter.validate_python(data)

        except (OSError, ValueError) as exc:
            raise NewsParserError(
                "Failed to read or validate news articles."
            ) from exc

        if not articles:
            raise NewsParserError("No news articles were returned.")

        return articles