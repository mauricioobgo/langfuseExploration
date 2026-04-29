# Langfuse Agentic Evaluation Starter

This repo is a local-first starter for:

- self-hosted Langfuse
- OpenAI SDK generation
- Google ADK judge workflows
- Google Cloud auth through ADC

The example app summarizes news with OpenAI, traces the request to Langfuse, and lets the eval service score that trace with Gemini-based ADK judges.

## Repo layout

- `main.py`: evaluation service
- `example_app/`: OpenAI-backed example app
- `evaluators/`: judge definitions
- `agentic/`: Google ADK workflow helpers
- `tracing/`: reusable Langfuse tracing decorator
- `docker-compose.yml`: local infrastructure entrypoint
- `docs/workflows.md`: workflow overview

## Architecture

```text
example app or external repo
  -> @llm_trace
  -> Langfuse trace tagged [repo, needs_eval, profile]

eval service
  -> polls Langfuse
  -> resolves profile
  -> builds ADK judge workflow
  -> runs Gemini judges
  -> writes scores back to Langfuse
```

## Local setup

1. Install dependencies:

```bash
uv sync
```

2. Authenticate with Google Cloud if you want ADC-based auth:

```bash
gcloud auth login
gcloud auth application-default login
```

3. Create `.env` from the example file and fill in at least:

- `GOOGLE_CLOUD_PROJECT`
- `OPENAI_API_KEY`
- `LANGFUSE_S3_EVENT_UPLOAD_BUCKET` (bucket name only, not `gs://...`)

4. If you want containers to use ADC, point `GCLOUD_CONFIG_DIR` at your host gcloud config directory.
   On Windows this is usually `C:/Users/<you>/AppData/Roaming/gcloud`.

## Docker Compose

The stack includes:

- Postgres
- ClickHouse
- Redis
- Langfuse web
- Langfuse worker
- eval service
- example app

Langfuse event storage is configured for **Google Cloud Storage**.

Start the stack:

```bash
docker compose up -d
```

Rebuild after code changes when using Docker Compose:

```bash
docker compose up -d --build
```

Key endpoints:

- Langfuse: http://localhost:3000
- Eval service: http://localhost:8000
- Example app: http://localhost:8001

## Runtime diagnostics

Both FastAPI services expose `GET /runtime`.

Use them to confirm:

- GCS-oriented Langfuse config
- ADC visibility
- OpenAI model selection
- ADK judge workflow mode
- mounted gcloud config path

## Example usage

Start the example app locally:

```bash
make news-app
```

Start the eval service locally:

```bash
make eval-service
```

Run ingestion:

```bash
make ingest
make ingest TOPICS="climate change rust"
```

## Important config

Core env vars:

- `LANGFUSE_HOST`
- `LANGFUSE_PUBLIC_KEY`
- `LANGFUSE_SECRET_KEY`
- `LANGFUSE_USE_GOOGLE_CLOUD_STORAGE`
- `LANGFUSE_S3_EVENT_UPLOAD_BUCKET`
- `LANGFUSE_S3_EVENT_UPLOAD_PREFIX`
- `LANGFUSE_GOOGLE_CLOUD_STORAGE_CREDENTIALS`
- `GCLOUD_CONFIG_DIR`
- `GOOGLE_GENAI_USE_VERTEXAI`
- `GOOGLE_CLOUD_PROJECT`
- `GOOGLE_CLOUD_LOCATION`
- `GOOGLE_API_KEY`
- `OPENAI_API_KEY`
- `OPENAI_SUMMARY_MODEL`
- `JUDGE_MODEL`
- `JUDGE_WORKFLOW_MODE`
- `ADK_APP_NAME`

## Notes

- Langfuse v3 still requires ClickHouse and Redis when self-hosted.
- This repo uses Google Cloud Storage for Langfuse event uploads.
- The example app keeps generation on the OpenAI SDK while evaluation runs through Google ADK.
