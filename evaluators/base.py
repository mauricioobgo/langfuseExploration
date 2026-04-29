import json
import logging
import re
from dataclasses import dataclass
from typing import Callable

from google.adk.agents import LlmAgent

from agentic.adk_runner import run_in_memory_workflow
from core.config import settings
from ingestion.langfuse_client import get_langfuse

logger = logging.getLogger(__name__)


@dataclass
class JudgeConfig:
    score_name: str
    prompt: str
    focus: str
    # Optional override for extracting (score_value, comment) from the raw JSON response.
    # Default: uses "score" and "comment" keys. open_questions uses "count" and serialises
    # the "questions" list as the comment.
    score_extractor: Callable[[dict], tuple[float, str]] | None = None


def _default_extractor(result: dict) -> tuple[float, str]:
    return float(result.get("score", 0.0)), str(result.get("comment", ""))


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_") or "judge"


def _normalise_judge_prompt(prompt: str) -> str:
    return (
        prompt.replace("{input}", "{trace_input_json}")
        .replace("{output}", "{trace_output_json}")
    )


def judge_output_key(config: JudgeConfig) -> str:
    return f"judge_{_slug(config.score_name)}_{_slug(config.focus)}"


def build_trace_state(input: dict, output: str | dict) -> dict[str, str]:
    output_str = json.dumps(output, indent=2) if isinstance(output, (dict, list)) else str(output)
    return {
        "trace_input_json": json.dumps(input, indent=2),
        "trace_output_json": output_str,
    }


def parse_judge_response(raw: str | dict) -> dict:
    if isinstance(raw, dict):
        return raw

    text = str(raw).strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if len(lines) >= 3:
            text = "\n".join(lines[1:-1]).strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            return json.loads(text[start : end + 1])
        raise


def extract_judge_result(config: JudgeConfig, raw: str | dict) -> tuple[float, str]:
    extractor = config.score_extractor or _default_extractor
    parsed = parse_judge_response(raw)
    return extractor(parsed)


def make_judge_agent(config: JudgeConfig) -> LlmAgent:
    return LlmAgent(
        name=f"{_slug(config.focus)}_judge",
        description=f"Structured evaluator for {config.focus}.",
        model=settings.JUDGE_MODEL,
        instruction=_normalise_judge_prompt(config.prompt),
        output_key=judge_output_key(config),
    )


async def _run_judge_with_adk(config: JudgeConfig, input: dict, output: str | dict) -> tuple[float, str]:
    result = await run_in_memory_workflow(
        root_agent=make_judge_agent(config),
        prompt="Evaluate the provided trace and return valid JSON only.",
        initial_state=build_trace_state(input=input, output=output),
        app_name=settings.ADK_APP_NAME,
    )
    raw_response = result.state.get(judge_output_key(config)) or result.final_response
    if not raw_response:
        raise ValueError(f"No ADK judge output captured for {config.focus}")
    return extract_judge_result(config, raw_response)


def make_judge(config: JudgeConfig) -> Callable:
    async def judge(trace_id: str, input: dict, output: str | dict, **kwargs) -> None:
        score_value, comment = await _run_judge_with_adk(config, input=input, output=output)

        lf = get_langfuse()
        lf.score(
            trace_id=trace_id,
            name=config.score_name,
            value=score_value,
            comment=comment,
        )
        lf.flush()

        logger.info("[%s] trace=%s score=%.3f", config.focus, trace_id, score_value)

    judge.judge_config = config
    judge.judge_output_key = judge_output_key(config)
    judge.judge_focus = config.focus
    return judge
