import os
from pathlib import Path

from core.config import settings


def _default_adc_path() -> Path:
    explicit = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
    if explicit:
        return Path(explicit)
    return Path.home() / ".config" / "gcloud" / "application_default_credentials.json"


def runtime_snapshot() -> dict:
    adc_path = _default_adc_path()
    gcloud_dir = Path.home() / ".config" / "gcloud"
    google_mode = "vertex_ai" if settings.GOOGLE_GENAI_USE_VERTEXAI else "api_key"
    google_ready = bool(settings.GOOGLE_API_KEY) if not settings.GOOGLE_GENAI_USE_VERTEXAI else bool(
        settings.GOOGLE_API_KEY or (settings.GOOGLE_CLOUD_PROJECT and adc_path.is_file())
    )

    return {
        "langfuse": {
            "host": settings.LANGFUSE_HOST,
            "local_host": settings.LANGFUSE_HOST.startswith(("http://localhost", "http://127.0.0.1", "http://langfuse-web")),
            "storage_backend": "gcs" if settings.LANGFUSE_USE_GOOGLE_CLOUD_STORAGE else "other",
            "gcs_enabled": settings.LANGFUSE_USE_GOOGLE_CLOUD_STORAGE,
            "event_bucket": settings.LANGFUSE_S3_EVENT_UPLOAD_BUCKET,
            "event_prefix": settings.LANGFUSE_S3_EVENT_UPLOAD_PREFIX,
            "gcs_credentials_configured": bool(settings.LANGFUSE_GOOGLE_CLOUD_STORAGE_CREDENTIALS),
        },
        "google_adk": {
            "mode": google_mode,
            "project_configured": bool(settings.GOOGLE_CLOUD_PROJECT),
            "location": settings.GOOGLE_CLOUD_LOCATION,
            "adc_path": str(adc_path),
            "adc_present": adc_path.is_file(),
            "api_key_configured": bool(settings.GOOGLE_API_KEY),
            "ready": google_ready,
        },
        "openai": {
            "model": settings.OPENAI_SUMMARY_MODEL,
            "api_key_configured": bool(settings.OPENAI_API_KEY),
        },
        "workflow": {
            "adk_app_name": settings.ADK_APP_NAME,
            "judge_mode": settings.JUDGE_WORKFLOW_MODE,
        },
        "database": {
            "url_configured": bool(settings.DATABASE_URL),
        },
        "docker": {
            "host_gcloud_config_dir": settings.GCLOUD_CONFIG_DIR or "./docker/gcloud-empty",
            "mounted_gcloud_dir": str(gcloud_dir),
            "mounted_gcloud_dir_present": gcloud_dir.is_dir(),
        },
    }
