import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from eval_profiles import PROFILES
from evaluators.orchestrator import run_evaluation_pipeline
from ingestion.langfuse_client import fetch_unscored_traces

logger = logging.getLogger(__name__)

_scheduler = AsyncIOScheduler()


async def _poll_and_evaluate() -> None:
    logger.info("Scheduler tick: checking for unscored traces")

    for profile_name, profile in PROFILES.items():
        try:
            traces = fetch_unscored_traces(
                trace_name=profile.trace_name,
                proxy_score_name=profile.proxy_score_name,
            )
            logger.info("Profile '%s': %d unscored traces", profile_name, len(traces))

            for trace in traces:
                try:
                    await run_evaluation_pipeline(
                        trace_id=trace.id,
                        input=trace.input or {},
                        output=trace.output or "",
                        judges=profile.judges,
                        repo=profile.trace_name,
                    )
                    logger.info("Evaluated trace %s (%s)", trace.id, profile_name)
                except Exception as exc:
                    logger.error(
                        "Pipeline failed for trace %s: %s", trace.id, exc
                    )

        except Exception as exc:
            logger.error("Error processing profile '%s': %s", profile_name, exc)


def start_scheduler() -> None:
    _scheduler.add_job(_poll_and_evaluate, "interval", minutes=5, id="eval_poll")
    _scheduler.start()
    logger.info("Eval scheduler started (5-minute interval)")


def stop_scheduler() -> None:
    _scheduler.shutdown(wait=False)
    logger.info("Eval scheduler stopped")
