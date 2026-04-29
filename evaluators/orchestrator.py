import logging
from typing import Callable

from google.adk.agents import ParallelAgent, SequentialAgent

from agentic.adk_runner import run_in_memory_workflow
from core.config import settings
from evaluators.base import build_trace_state, extract_judge_result, make_judge_agent
from ingestion.langfuse_client import get_langfuse

logger = logging.getLogger(__name__)


async def _run_legacy_judges(
    trace_id: str,
    input: dict,
    output: str | dict,
    judges: list[Callable],
    repo: str,
) -> None:
    for judge in judges:
        try:
            await judge(trace_id=trace_id, input=input, output=output)
        except Exception as exc:
            logger.error(
                "Judge %s failed for trace %s (repo=%s): %s",
                getattr(judge, "__name__", repr(judge)),
                trace_id,
                repo,
                exc,
            )


async def _run_agentic_judges(
    trace_id: str,
    input: dict,
    output: str | dict,
    judges: list[Callable],
    repo: str,
) -> None:
    configs = [judge.judge_config for judge in judges]
    agents = [make_judge_agent(config) for config in configs]
    root_agent_cls = ParallelAgent if settings.JUDGE_WORKFLOW_MODE == "parallel" else SequentialAgent
    root_agent = root_agent_cls(
        name=f"{repo}_judge_workflow",
        description=f"Runs {len(agents)} evaluation judges for {repo}.",
        sub_agents=agents,
    )

    result = await run_in_memory_workflow(
        root_agent=root_agent,
        prompt="Evaluate the trace using each specialist judge and return valid JSON only.",
        initial_state=build_trace_state(input=input, output=output),
        app_name=settings.ADK_APP_NAME,
    )

    lf = get_langfuse()
    for judge in judges:
        config = judge.judge_config
        raw_response = result.state.get(judge.judge_output_key)
        if not raw_response:
            logger.error(
                "Judge %s produced no workflow output for trace %s (repo=%s)",
                getattr(judge, "__name__", repr(judge)),
                trace_id,
                repo,
            )
            continue

        try:
            score_value, comment = extract_judge_result(config, raw_response)
            lf.score(
                trace_id=trace_id,
                name=config.score_name,
                value=score_value,
                comment=comment,
            )
            logger.info("[%s] trace=%s score=%.3f", config.focus, trace_id, score_value)
        except Exception as exc:
            logger.error(
                "Judge %s failed while parsing/scoring trace %s (repo=%s): %s",
                getattr(judge, "__name__", repr(judge)),
                trace_id,
                repo,
                exc,
            )
    lf.flush()


async def run_evaluation_pipeline(
    trace_id: str,
    input: dict,
    output: str | dict,
    judges: list[Callable],
    repo: str,
) -> None:
    """
    Run each judge in sequence. A failing judge is logged and skipped so the
    remaining judges always execute.
    """
    agentic_ready = all(hasattr(judge, "judge_config") and hasattr(judge, "judge_output_key") for judge in judges)
    if not agentic_ready:
        await _run_legacy_judges(trace_id=trace_id, input=input, output=output, judges=judges, repo=repo)
        return

    try:
        await _run_agentic_judges(trace_id=trace_id, input=input, output=output, judges=judges, repo=repo)
    except Exception as exc:
        logger.error(
            "Agentic judge workflow failed for trace %s (repo=%s): %s; falling back to direct judge calls",
            trace_id,
            repo,
            exc,
        )
        await _run_legacy_judges(trace_id=trace_id, input=input, output=output, judges=judges, repo=repo)
