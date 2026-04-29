from pydantic import BaseModel, Field


class SummarizeRequest(BaseModel):
    topic: str = Field(..., description="Search topic or keyword", examples=["artificial intelligence"])
    article_limit: int = Field(5, ge=1, le=20, description="Max articles to fetch per source")
    sources: list[str] = Field(
        default=["hackernews"],
        description="News sources to query. Options: 'hackernews', 'newsapi' (requires NEWSAPI_KEY)",
    )


class Article(BaseModel):
    title: str
    url: str
    source: str
    snippet: str = ""


class NewsSummary(BaseModel):
    headline: str
    key_points: list[str]
    sources_referenced: list[str]
    sentiment: str
    topic: str
    article_count: int


class SummarizeResponse(BaseModel):
    summary: NewsSummary
    articles_used: list[Article]
