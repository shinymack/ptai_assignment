from functools import lru_cache
import json

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "PrimeTrade Assignment API"
    environment: str = "development"
    api_v1_prefix: str = "/api/v1"
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/primetrade"
    redis_url: str = "redis://localhost:6379/0"
    db_pool_pre_ping: bool = True
    db_pool_recycle_seconds: int = 180
    db_pool_size: int = 5
    db_max_overflow: int = 10
    jwt_secret: str = "change-me-with-at-least-32-characters"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 15
    jwt_refresh_expire_days: int = 7
    secure_cookies: bool = False
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])
    task_cache_ttl_seconds: int = 60
    bootstrap_admin_email: str | None = None
    bootstrap_admin_password: str | None = None
    bootstrap_admin_name: str = "Admin User"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("cors_origins", mode="before")
    @classmethod
    def split_cors_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            raw_value = value.strip()
            if not raw_value:
                return []
            if raw_value.startswith("["):
                parsed = json.loads(raw_value)
                if not isinstance(parsed, list):
                    raise ValueError("CORS_ORIGINS JSON value must be a list.")
                return [str(origin).strip() for origin in parsed if str(origin).strip()]
            raise ValueError(
                "CORS_ORIGINS must be a JSON array string, for example [\"https://app.vercel.app\"].",
            )
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
