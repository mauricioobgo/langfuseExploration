from typing import Literal

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    LANGFUSE_PUBLIC_KEY: str
    LANGFUSE_SECRET_KEY: str
    LANGFUSE_HOST: str = "http://localhost:3000"
    LANGFUSE_USE_GOOGLE_CLOUD_STORAGE: bool = True
    LANGFUSE_S3_EVENT_UPLOAD_BUCKET: str = ""
    LANGFUSE_S3_EVENT_UPLOAD_PREFIX: str = "events/"
    LANGFUSE_GOOGLE_CLOUD_STORAGE_CREDENTIALS: str = ""

    # Google AI auth. Prefer ADC via `gcloud auth application-default login`.
    GOOGLE_GENAI_USE_VERTEXAI: bool = True
    GOOGLE_CLOUD_PROJECT: str = ""
    GOOGLE_CLOUD_LOCATION: str = "us-central1"
    GOOGLE_API_KEY: str = ""

    JUDGE_MODEL: str = "gemini-2.0-flash"
    JUDGE_WORKFLOW_MODE: Literal["parallel", "sequential"] = "parallel"
    ADK_APP_NAME: str = "langfuse-local-agentic"

    OPENAI_API_KEY: str = ""
    OPENAI_SUMMARY_MODEL: str = "gpt-4o-mini"

    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/newsdb"
    NEWSAPI_KEY: str = ""
    INGEST_TOPICS: str = "AI,technology,open source"
    GCLOUD_CONFIG_DIR: str = ""

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
