import json
import logging
from datetime import datetime
from typing import Optional

from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlmodel import Field, SQLModel, col, select

from core.config import settings

logger = logging.getLogger(__name__)

_engine = None
_async_session: async_sessionmaker | None = None


# ─────────────────────────────────────────────────────────────────────────────
# Table models
# ─────────────────────────────────────────────────────────────────────────────

class Article(SQLModel, table=True):
    __tablename__ = "articles"

    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    url: Optional[str] = Field(default=None, unique=True)
    source: Optional[str] = None
    snippet: Optional[str] = None
    topic: Optional[str] = None
    fetched_at: datetime = Field(default_factory=datetime.utcnow)


class Summary(SQLModel, table=True):
    __tablename__ = "summaries"

    id: Optional[int] = Field(default=None, primary_key=True)
    topic: str
    headline: Optional[str] = None
    key_points: Optional[str] = None       # JSON-serialised list
    sources_referenced: Optional[str] = None  # JSON-serialised list
    sentiment: Optional[str] = None
    article_count: Optional[int] = None
    trace_id: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


# ─────────────────────────────────────────────────────────────────────────────
# Lifecycle
# ─────────────────────────────────────────────────────────────────────────────

async def init_db() -> None:
    """Create the async engine, session factory, and run table migrations."""
    global _engine, _async_session
    _engine = create_async_engine(settings.DATABASE_URL, pool_size=5, max_overflow=10)
    _async_session = async_sessionmaker(_engine, class_=AsyncSession, expire_on_commit=False)
    async with _engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    logger.info("Database engine initialised (SQLModel / SQLAlchemy async)")


async def close_engine() -> None:
    global _engine
    if _engine:
        await _engine.dispose()
        _engine = None
        logger.info("Database engine disposed")


# ─────────────────────────────────────────────────────────────────────────────
# Write operations
# ─────────────────────────────────────────────────────────────────────────────

async def upsert_articles(articles: list[dict]) -> int:
    """Insert articles, skipping duplicates by URL. Returns the number submitted."""
    if not articles:
        return 0
    rows = [
        {
            "title": a.get("title", ""),
            "url": a.get("url") or None,
            "source": a.get("source", ""),
            "snippet": a.get("snippet", ""),
            "topic": a.get("topic", ""),
            "fetched_at": datetime.utcnow(),
        }
        for a in articles
    ]
    async with _async_session() as session:
        stmt = pg_insert(Article).values(rows).on_conflict_do_nothing(index_elements=["url"])
        await session.execute(stmt)
        await session.commit()
    return len(articles)


async def save_summary(topic: str, summary: dict, trace_id: str = "") -> int:
    """Persist a generated summary. Returns the new row id."""
    record = Summary(
        topic=topic,
        headline=summary.get("headline", ""),
        key_points=json.dumps(summary.get("key_points", [])),
        sources_referenced=json.dumps(summary.get("sources_referenced", [])),
        sentiment=summary.get("sentiment", ""),
        article_count=int(summary.get("article_count", 0)),
        trace_id=trace_id,
    )
    async with _async_session() as session:
        session.add(record)
        await session.commit()
        await session.refresh(record)
    return record.id


# ─────────────────────────────────────────────────────────────────────────────
# Read operations
# ─────────────────────────────────────────────────────────────────────────────

async def get_recent_articles(topic: str | None = None, limit: int = 50) -> list[dict]:
    async with _async_session() as session:
        stmt = select(Article)
        if topic:
            stmt = stmt.where(col(Article.topic).ilike(f"%{topic}%"))
        stmt = stmt.order_by(col(Article.fetched_at).desc()).limit(limit)
        result = await session.exec(stmt)
        rows = result.all()
    return [r.model_dump() for r in rows]


async def get_recent_summaries(topic: str | None = None, limit: int = 20) -> list[dict]:
    async with _async_session() as session:
        stmt = select(Summary)
        if topic:
            stmt = stmt.where(col(Summary.topic).ilike(f"%{topic}%"))
        stmt = stmt.order_by(col(Summary.created_at).desc()).limit(limit)
        result = await session.exec(stmt)
        rows = result.all()
    return [r.model_dump() for r in rows]
