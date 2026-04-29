import json
import logging

from openai import AsyncOpenAI

from core.config import settings
from example_app import db
from example_app.news_client import fetch_articles
from example_app.schemas import SummarizeRequest
from tracing.decorator import llm_trace

logger = logging.getLogger(__name__)

_client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

_SYSTEM_PROMPT = """
You are an expert news analyst. Given a list of news articles, produce a concise, accurate
structured summary. Return valid JSON with exactly these fields:

{
  "headline": "<single-sentence headline capturing the main story>",
  "key_points": ["<point 1>", ..., "<point N>"],   // 3 to 5 items
  "sources_referenced": ["<source name>", ...],
  "sentiment": "<positive|neutral|negative>",
  "topic": "<topic as provided>",
  "article_count": <integer number of articles you used>
}

Rules:
- key_points must have between 3 and 5 items
- sentiment must be exactly one of: positive, neutral, negative
- Every factual claim must be grounded in the provided articles
- Do not add information not present in the articles
""".strip()


@llm_trace(profile="news_summary", repo="example_app")
async def _run_llm(payload: dict) -> dict:
    """
    Inner function wrapped by @llm_trace.
    payload = {"topic": str, "articles": list[dict]}

    Storing articles inside the trace input means the faithfulness judge has
    full source material to verify claims against.
    """
    topic = payload["topic"]
    articles = payload["articles"]

    articles_text = "\n\n---\n\n".join(
        f"Title: {a['title']}\nSource: {a['source']}\nURL: {a['url']}\n{a['snippet']}"
        for a in articles
    )

    response = await _client.chat.completions.create(
        model=settings.OPENAI_SUMMARY_MODEL,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": f"Topic: {topic}\n\nArticles:\n\n{articles_text}"},
        ],
    )

    return json.loads(response.choices[0].message.content)


async def summarize_news(request: SummarizeRequest) -> tuple[dict, list[dict]]:
    """
    Public entry point used by the FastAPI routes and the ingest script.

    Flow: fetch articles -> call traced LLM -> persist both articles and summary to DB.
    Returns (summary_dict, articles_list).
    """
    articles = await fetch_articles(
        topic=request.topic,
        sources=request.sources,
        limit=request.article_limit,
        newsapi_key=settings.NEWSAPI_KEY,
    )

    if not articles:
        logger.warning("No articles found for topic '%s'", request.topic)
        articles = [{"title": "No articles found", "url": "", "source": "N/A", "snippet": "", "topic": request.topic}]

    for a in articles:
        a.setdefault("topic", request.topic)

    payload = {"topic": request.topic, "articles": articles}
    summary = await _run_llm(payload)

    # Persist to PostgreSQL (fire-and-forget style — errors are logged, not raised)
    try:
        await db.upsert_articles(articles)
        await db.save_summary(topic=request.topic, summary=summary)
    except Exception as exc:
        logger.warning("DB persistence failed (non-fatal): %s", exc)

    return summary, articles
