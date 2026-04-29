# Workflows

## Evaluation flow

1. A producer emits a trace with `@llm_trace`.
2. Langfuse stores the trace and tags it with `needs_eval`.
3. The eval service polls Langfuse for unscored traces.
4. The eval profile resolves the correct judges.
5. The orchestrator builds an ADK workflow from those judges.
6. Judge outputs are parsed and written back to Langfuse as scores.

## Example app flow

1. The example app fetches articles.
2. It summarizes them with the OpenAI SDK.
3. The result is traced to Langfuse.
4. Articles and summaries are stored in Postgres.
5. The eval service later scores the trace.

## Storage and auth

- Langfuse uses Google Cloud Storage for event uploads.
- ADC via `gcloud auth application-default login` is the preferred local auth path.
- `GCLOUD_CONFIG_DIR` is mounted into the relevant containers for local Docker runs.
