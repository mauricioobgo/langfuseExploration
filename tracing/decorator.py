import functools
import logging
from typing import Callable

from ingestion.langfuse_client import get_langfuse

logger = logging.getLogger(__name__)


def llm_trace(profile: str, repo: str, input_resolver: Callable | None = None):
    """
    Wrap an async function so every call is recorded as a Langfuse trace.

    The trace is tagged [repo, "needs_eval", profile] so the eval scheduler
    can pick it up. The first positional argument is used as trace input
    (auto-serialised if it is a Pydantic model). Return value becomes output.

    input_resolver: optional callable(raw_first_arg) -> dict for cases where
    the first argument is not the full payload (e.g. a patient ID).
    """

    def decorator(func):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            raw_input = args[0] if args else next(iter(kwargs.values()), None)

            if input_resolver is not None:
                trace_input = input_resolver(raw_input)
            elif hasattr(raw_input, "model_dump"):
                trace_input = raw_input.model_dump()
            elif isinstance(raw_input, dict):
                trace_input = raw_input
            else:
                trace_input = {"value": str(raw_input)}

            lf = get_langfuse()
            trace = lf.trace(
                name=profile,
                input=trace_input,
                tags=[repo, "needs_eval", profile],
            )

            try:
                result = await func(*args, **kwargs)
                output = result if isinstance(result, (str, dict, list)) else str(result)
                trace.update(output=output)
                lf.flush()
                return result
            except Exception as exc:
                trace.update(metadata={"error": str(exc), "error_type": type(exc).__name__})
                lf.flush()
                logger.error("llm_trace caught exception in %s: %s", func.__name__, exc)
                raise

        return wrapper

    return decorator
