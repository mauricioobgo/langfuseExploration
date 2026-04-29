import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query

from core.runtime import runtime_snapshot
from example_app import db
from example_app.agent import summarize_news
from example_app.schemas import Article, NewsSummary, SummarizeRequest, SummarizeResponse

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI):
    await db.init_db()
    yield
    await db.close_engine()


app = FastAPI(
    title="News Summarizer Agent",
    description=(
        "Fetches articles from HackerNews (and optionally NewsAPI), summarises them with OpenAI, "
        "persists both articles and summaries to PostgreSQL, and emits a Langfuse trace tagged "
        "'news_summary' so the eval service can score it automatically."
    ),
    version="0.1.0",
    lifespan=lifespan,
)


@app.post("/summarize", response_model=SummarizeResponse)
async def summarize_post(request: SummarizeRequest):
    """Summarise news articles for a given topic."""
    try:
        summary_dict, articles = await summarize_news(request)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return SummarizeResponse(
        summary=NewsSummary(**summary_dict),
        articles_used=[Article(**a) for a in articles],
    )


@app.get("/summarize", response_model=SummarizeResponse)
async def summarize_get(
    topic: str = Query(..., description="Topic to search for"),
    article_limit: int = Query(5, ge=1, le=20),
    sources: list[str] = Query(default=["hackernews"]),
):
    """GET convenience endpoint - same as POST but with query params."""
    request = SummarizeRequest(topic=topic, article_limit=article_limit, sources=sources)
    try:
        summary_dict, articles = await summarize_news(request)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return SummarizeResponse(
        summary=NewsSummary(**summary_dict),
        articles_used=[Article(**a) for a in articles],
    )


@app.get("/articles")
async def list_articles(
    topic: str | None = Query(None, description="Filter by topic (partial match)"),
    limit: int = Query(50, ge=1, le=200),
):
    """Return recently ingested articles from the database."""
    return await db.get_recent_articles(topic=topic, limit=limit)


@app.get("/summaries")
async def list_summaries(
    topic: str | None = Query(None),
    limit: int = Query(20, ge=1, le=100),
):
    """Return previously generated summaries from the database."""
    return await db.get_recent_summaries(topic=topic, limit=limit)


@app.get("/health")
async def health():
    return {"status": "ok", "openai_model": runtime_snapshot()["openai"]["model"]}


@app.get("/runtime")
async def runtime():
    return runtime_snapshot()
