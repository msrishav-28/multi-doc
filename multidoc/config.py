from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="MULTIDOC_", env_file=".env", extra="ignore")

    database_url: str = "sqlite:///data/multidoc.db"
    storage_dir: Path = Path("data/storage")
    max_upload_mb: int = 100
    admin_password: str | None = None
    api_keys: list[str] = Field(default_factory=list)
    default_processor: str = "balanced"
    enable_gpu: bool = False
    log_level: str = "info"
    session_secret: str = "multidoc-local-dev-secret-change-me"
    secure_cookies: bool = False
    processing_timeout_seconds: int = 900

    @field_validator("api_keys", mode="before")
    @classmethod
    def split_api_keys(cls, value: object) -> list[str]:
        if value is None or value == "":
            return []
        if isinstance(value, str):
            return [part.strip() for part in value.split(",") if part.strip()]
        if isinstance(value, list):
            return [str(part).strip() for part in value if str(part).strip()]
        raise TypeError("MULTIDOC_API_KEYS must be a comma-separated string")

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def auth_enabled(self) -> bool:
        return bool(self.admin_password or self.api_keys)


@lru_cache
def get_settings() -> Settings:
    return Settings()
