
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "Personal AI Operating System"
    app_version: str = "2.0.0"
    environment: str = "development"

    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen3:4b-instruct-2507-q4_K_M"

    answer_timeout: int = Field(default=180, gt=0)
    summarization_timeout: int = Field(default=300, gt=0)

    max_upload_size: int = Field(default=10 * 1024 * 1024, gt=0)

    question_rate_limit: int = Field(default=20, gt=0)
    upload_rate_limit: int = Field(default=5, gt=0)
    rate_limit_window_seconds: int = Field(default=60, gt=0)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
