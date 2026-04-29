"""
Manual news ingestion entrypoint.

Usage:
    uv run ingest                          # uses INGEST_TOPICS env var
    uv run ingest AI technology robotics   # override topics from CLI
    docker compose run --rm ingest         # inside Docker

What it does:
    1. Connects to PostgreSQL
    2. For each topic: fetches articles from HackerNews (and NewsAPI if key set)
    3. Upserts articles into the `articles` table
    4. Optionally generates a summary for each topic (triggers a Langfuse trace)

Set GENERATE_SUMMARIES=true in .env to also produce summaries during ingestion.
"""
import asyncio
import logging
import os
import sys

from core.config import settings
from example_app.db import close_engine, init_db, upsert_articles
from example_app.news_client import fetch_articles

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

GENERATE_SUMMARIES = os.environ.get("GENERATE_SUMMARIES", "false").lower() == "true"


async def ingest_topic(topic: str) -> None:
    logger.info("Ingesting topic: %r", topic)
    articles = await fetch_articles(
        topic=topic,
        sources=["hackernews", "newsapi"] if settings.NEWSAPI_KEY else ["hackernews"],
        limit=10,
        newsapi_key=settings.NEWSAPI_KEY,
    )
    for a in articles:
        a["topic"] = topic

    count = await upsert_articles(articles)
    logger.info("  -> %d articles fetched, upserted into DB (URL dedup applied)", count)

    if GENERATE_SUMMARIES:
        from example_app.agent import summarize_news
        from example_app.schemas import SummarizeRequest

        req = SummarizeRequest(topic=topic, article_limit=len(articles))
        summary, _ = await summarize_news(req)
        logger.info("  -> Summary generated: %s", summary.get("headline", ""))


async def main(topics: list[str]) -> None:
    await init_db()
    try:
        for topic in topics:
            try:
                await ingest_topic(topic)
            except Exception as exc:
                logger.error("Failed to ingest topic %r: %s", topic, exc)
    finally:
        await close_engine()

    logger.info("Ingestion complete for %d topic(s)", len(topics))


if __name__ == "__main__":
    raw_topics = sys.argv[1:] or settings.INGEST_TOPICS.split(",")
    topic_list = [t.strip() for t in raw_topics if t.strip()]
    asyncio.run(main(topic_list))
