import logging

import httpx

logger = logging.getLogger(__name__)

_HN_SEARCH_URL = "https://hn.algolia.com/api/v1/search"
_NEWSAPI_URL = "https://newsapi.org/v2/everything"


async def fetch_hackernews(topic: str, limit: int = 5) -> list[dict]:
    """Fetch top HackerNews stories matching topic via the free Algolia API."""
    params = {"query": topic, "tags": "story", "hitsPerPage": limit}
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(_HN_SEARCH_URL, params=params)
        resp.raise_for_status()

    articles = []
    for hit in resp.json().get("hits", []):
        articles.append(
            {
                "title": hit.get("title", ""),
                "url": hit.get("url", f"https://news.ycombinator.com/item?id={hit.get('objectID')}"),
                "source": "HackerNews",
                "snippet": (hit.get("story_text") or "")[:500],
            }
        )
    return articles


async def fetch_newsapi(topic: str, api_key: str, limit: int = 5) -> list[dict]:
    """
    Fetch articles from NewsAPI (https://newsapi.org — free tier: 100 req/day).
    Requires NEWSAPI_KEY in .env.
    """
    params = {
        "q": topic,
        "pageSize": limit,
        "apiKey": api_key,
        "language": "en",
        "sortBy": "publishedAt",
    }
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(_NEWSAPI_URL, params=params)
        resp.raise_for_status()

    articles = []
    for a in resp.json().get("articles", []):
        articles.append(
            {
                "title": a.get("title", ""),
                "url": a.get("url", ""),
                "source": a.get("source", {}).get("name", "NewsAPI"),
                "snippet": (a.get("description") or a.get("content") or "")[:500],
            }
        )
    return articles


async def fetch_articles(topic: str, sources: list[str], limit: int, newsapi_key: str = "") -> list[dict]:
    articles: list[dict] = []

    if "hackernews" in sources:
        try:
            articles.extend(await fetch_hackernews(topic, limit))
        except Exception as exc:
            logger.warning("HackerNews fetch failed: %s", exc)

    if "newsapi" in sources and newsapi_key:
        try:
            articles.extend(await fetch_newsapi(topic, newsapi_key, limit))
        except Exception as exc:
            logger.warning("NewsAPI fetch failed: %s", exc)

    return articles
