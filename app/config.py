from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "local"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    log_level: str = "INFO"
    api_key: str | None = None
    storage_backend: Literal["local", "filesystem", "s3"] = "local"
    local_storage_path: Path = Path(".local_storage")
    aws_region: str = "sa-east-1"
    s3_bucket_name: str | None = None
    s3_data_prefix: str = "data"
    s3_model_prefix: str = "models/production"
    s3_predictions_prefix: str = "predictions"
    s3_jobs_prefix: str = "state/jobs"
    model_object_key: str = "models/production/model.pt"
    scheduler_enabled: bool = True
    scheduler_interval_seconds: int = 60
    max_processing_attempts: int = 3
    max_upload_size_bytes: int = 10 * 1024 * 1024
    model_id: str = "deterministic-baseline-v1"
    forecast_horizon: int = 12
    input_schema_version: str = "1.0"
    allowed_content_types: set[str] = Field(
        default_factory=lambda: {
            "text/csv",
            "application/csv",
            "application/vnd.ms-excel",
            "text/plain",
        }
    )

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def storage_root(self) -> Path:
        return self.local_storage_path


@lru_cache
def get_settings() -> Settings:
    return Settings()
