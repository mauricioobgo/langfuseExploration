from datetime import datetime, timedelta

from langfuse import Langfuse

from core.config import settings

_langfuse: Langfuse | None = None


def get_langfuse() -> Langfuse:
    global _langfuse
    if _langfuse is None:
        _langfuse = Langfuse(
            public_key=settings.LANGFUSE_PUBLIC_KEY,
            secret_key=settings.LANGFUSE_SECRET_KEY,
            host=settings.LANGFUSE_HOST,
        )
    return _langfuse


def fetch_unscored_traces(
    trace_name: str,
    hours_back: int = 24,
    limit: int = 50,
    proxy_score_name: str = "faithfulness",
) -> list:
    """
    Return traces tagged 'needs_eval' that have not yet received proxy_score_name.
    proxy_score_name is used as a cheap proxy for "not yet evaluated at all".
    """
    lf = get_langfuse()
    from_ts = datetime.utcnow() - timedelta(hours=hours_back)

    response = lf.fetch_traces(
        name=trace_name,
        tags=["needs_eval"],
        limit=limit,
        from_timestamp=from_ts,
    )

    unscored = []
    for trace in response.data:
        existing_score_names = {s.name for s in (trace.scores or [])}
        if proxy_score_name not in existing_score_names:
            unscored.append(trace)

    return unscored
