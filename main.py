import logging
from contextlib import asynccontextmanager

from fastapi import BackgroundTasks, FastAPI, HTTPException
from pydantic import BaseModel

from core.runtime import runtime_snapshot
from eval_profiles import PROFILES
from evaluators.orchestrator import run_evaluation_pipeline
from ingestion.langfuse_client import fetch_unscored_traces, get_langfuse
from scheduler import start_scheduler, stop_scheduler

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    start_scheduler()
    yield
    stop_scheduler()


app = FastAPI(
    title="LLM Evaluation Service",
    description="Offline LLM-as-judge pipeline. Polls Langfuse for unscored traces and writes evaluation scores back.",
    version="0.1.0",
    lifespan=lifespan,
)


class EvaluateRequest(BaseModel):
    trace_id: str
    profile: str = ""


class EvaluateResponse(BaseModel):
    status: str
    trace_id: str


async def _evaluate_trace(trace_id: str, profile_name: str) -> None:
    lf = get_langfuse()
    trace = lf.fetch_trace(trace_id)
    if trace is None:
        logger.error("Trace %s not found in Langfuse", trace_id)
        return

    resolved_profile_name = profile_name or (trace.name or "")
    profile = PROFILES.get(resolved_profile_name)
    if profile is None:
        logger.error("No eval profile for '%s' (trace %s)", resolved_profile_name, trace_id)
        return

    await run_evaluation_pipeline(
        trace_id=trace_id,
        input=trace.input or {},
        output=trace.output or "",
        judges=profile.judges,
        repo=resolved_profile_name,
    )


@app.post("/evaluate", response_model=EvaluateResponse)
async def evaluate_trace(body: EvaluateRequest, background_tasks: BackgroundTasks):
    """
    Queue a specific trace for immediate evaluation.
    profile is optional - if omitted, it is inferred from the trace name.
    """
    if not body.trace_id:
        raise HTTPException(status_code=422, detail="trace_id is required")

    background_tasks.add_task(_evaluate_trace, body.trace_id, body.profile)
    return EvaluateResponse(status="queued", trace_id=body.trace_id)


@app.get("/profiles")
async def list_profiles():
    return {
        name: {
            "trace_name": p.trace_name,
            "judges": [getattr(j, "__name__", repr(j)) for j in p.judges],
            "proxy_score_name": p.proxy_score_name,
        }
        for name, p in PROFILES.items()
    }


@app.get("/health")
async def health():
    return {"status": "ok", "judge_workflow_mode": runtime_snapshot()["workflow"]["judge_mode"]}


@app.get("/runtime")
async def runtime():
    return runtime_snapshot()
