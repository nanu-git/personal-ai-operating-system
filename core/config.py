
import json
from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field, field_validator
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

    jwt_secret_key: str = Field(min_length=32)

    access_token_expire_minutes: int = Field(default=30, gt=0)

    # Foundation settings (PAIOS_* env names kept from the v1 patch).
    storage_dir: Path = Field(
        default=Path(__file__).resolve().parent.parent / "storage",
        validation_alias=AliasChoices("PAIOS_STORAGE_DIR", "storage_dir"),
    )
    relevance_threshold: float = Field(
        default=1.25, ge=0,
        validation_alias=AliasChoices("PAIOS_RELEVANCE_THRESHOLD", "relevance_threshold"),
    )
    chunk_size: int = Field(
        default=200, gt=0,
        validation_alias=AliasChoices("PAIOS_CHUNK_SIZE", "chunk_size"),
    )
    chunk_overlap: int = Field(
        default=40, ge=0,
        validation_alias=AliasChoices("PAIOS_CHUNK_OVERLAP", "chunk_overlap"),
    )
    mcp_host: str = Field(
        default="127.0.0.1",
        validation_alias=AliasChoices("PAIOS_MCP_HOST", "mcp_host"),
    )
    mcp_port: int = Field(
        default=8001, gt=0, lt=65536,
        validation_alias=AliasChoices("PAIOS_MCP_PORT", "mcp_port"),
    )
    api_key: str | None = Field(
        default=None,
        validation_alias=AliasChoices("PAIOS_API_KEY", "api_key"),
    )
    # Personal project names live in env/.env, never hardcoded in code.
    # PAIOS_PROJECT_ALIASES='{"invoice": "Invoice Automation"}'
    project_aliases: dict = Field(
        default={"personal ai operating system": "Personal AI Operating System"},
        validation_alias=AliasChoices("PAIOS_PROJECT_ALIASES", "project_aliases"),
    )
    # PAIOS_PROJECT_KEYWORDS='{"Invoice Automation": ["invoice"]}'
    project_keywords: dict = Field(
        default={},
        validation_alias=AliasChoices("PAIOS_PROJECT_KEYWORDS", "project_keywords"),
    )

    @field_validator("project_aliases", "project_keywords", mode="before")
    @classmethod
    def _parse_json_dict(cls, value):
        if isinstance(value, str):
            try:
                parsed = json.loads(value)
            except ValueError:
                return {}
            return parsed if isinstance(parsed, dict) else {}
        return value

    @property
    def ollama_url(self) -> str:
        return f"{self.ollama_base_url.rstrip('/')}/api/chat"

    @property
    def mcp_url(self) -> str:
        return f"http://{self.mcp_host}:{self.mcp_port}/mcp"

    @property
    def chroma_dir(self) -> Path:
        return self.storage_dir / "chroma_db"

    @property
    def original_files_dir(self) -> Path:
        return self.storage_dir / "original_files"

    @property
    def processed_dir(self) -> Path:
        return self.storage_dir / "processed"

    @property
    def summaries_dir(self) -> Path:
        return self.storage_dir / "summaries"

    @property
    def conversations_db(self) -> Path:
        return self.storage_dir / "conversations.db"

@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
