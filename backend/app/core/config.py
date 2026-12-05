"""Environment-driven application settings."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.constants import (
    MAX_COST_USD_CEILING,
    MAX_ESCALATIONS_CEILING,
    MAX_TIMEOUT_SECONDS,
)

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    app_env: str = "development"
    log_level: str = "INFO"
    database_url: str = "sqlite:///data/neuroroute.db"
    upload_dir: str = "data/uploads"
    vector_store_dir: str = "data/vector_store"
    max_upload_mb: int = Field(10, gt=0, le=50)
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    enable_mock_execution: bool = True
    default_max_cost_usd: float = Field(0.05, gt=0, le=MAX_COST_USD_CEILING)
    default_timeout_seconds: int = Field(60, gt=0, le=MAX_TIMEOUT_SECONDS)
    default_max_escalations: int = Field(1, ge=0, le=MAX_ESCALATIONS_CEILING)

    # Optional vendor-neutral OpenAI-compatible provider configuration.
    llm_base_url: str | None = None
    llm_api_key: str | None = None

    small_llm_model: str | None = None
    small_llm_base_url: str | None = None
    small_llm_api_key: str | None = None
    small_llm_input_cost_per_1k: float | None = Field(None, ge=0)
    small_llm_output_cost_per_1k: float | None = Field(None, ge=0)

    large_llm_model: str | None = None
    large_llm_base_url: str | None = None
    large_llm_api_key: str | None = None
    large_llm_input_cost_per_1k: float | None = Field(None, ge=0)
    large_llm_output_cost_per_1k: float | None = Field(None, ge=0)

    vision_llm_model: str | None = None
    vision_llm_base_url: str | None = None
    vision_llm_api_key: str | None = None
    vision_llm_input_cost_per_1k: float | None = Field(None, ge=0)
    vision_llm_output_cost_per_1k: float | None = Field(None, ge=0)

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    def resolve_path(self, value: str) -> Path:
        path = Path(value)
        return path if path.is_absolute() else BACKEND_DIR / path

    @property
    def resolved_database_url(self) -> str:
        prefix = "sqlite:///"
        if self.database_url.startswith(prefix) and ":memory:" not in self.database_url:
            path = self.resolve_path(self.database_url.removeprefix(prefix))
            path.parent.mkdir(parents=True, exist_ok=True)
            return f"{prefix}{path.as_posix()}"
        return self.database_url


@lru_cache
def get_settings() -> Settings:
    return Settings()
