# GitHub Copilot Instructions

## Project purpose

This repo is a Langfuse-centered evaluation starter:

- Langfuse is self-hosted with Docker Compose
- Langfuse event storage uses Google Cloud Storage
- generation stays on the OpenAI SDK
- evaluation runs through Google ADK judge workflows

## Tech stack

- Python 3.12
- FastAPI
- UV
- OpenAI Python SDK
- Google ADK
- Langfuse Python SDK
- PostgreSQL
- SQLAlchemy async + SQLModel
- Docker Compose
- APScheduler

## Conventions

- Prefer async code for IO paths
- Read config from `core/config.py`
- Keep Langfuse tracing logic inside `tracing/`
- Keep judge definitions inside `evaluators/`
- Keep orchestration logic in `evaluators/orchestrator.py` and `agentic/`
- Do not add a second Dockerfile
- Use `uv` for dependency management

## Key invariants

1. Traces emitted by `@llm_trace` must include `needs_eval`.
2. Judge outputs must end up as Langfuse scores.
3. The example app should keep working with OpenAI SDK generation.
4. ADC through `gcloud auth application-default login` is the preferred local auth path.
5. Langfuse storage config should stay GCS-oriented and must not reintroduce MinIO.

## Useful entry points

- `main.py`: eval service
- `scheduler.py`: polling loop
- `evaluators/base.py`: judge factory
- `evaluators/orchestrator.py`: ADK judge workflow
- `example_app/agent.py`: OpenAI summarizer
- `example_app/db.py`: persistence
- `tracing/decorator.py`: external repo integration point
