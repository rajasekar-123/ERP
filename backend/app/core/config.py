from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "ERP Platform"
    environment: str = "development"
    database_url: str = "sqlite+aiosqlite:///./erp_dev.db"
    # MUST be overridden outside development; enforced in validate_for_environment().
    secret_key: str = "dev-only-insecure-secret-change-me-32bytes!"
    access_token_minutes: int = 15
    refresh_token_days: int = 7
    jwt_algorithm: str = "HS256"
    cors_origins: list[str] = ["http://localhost:5173"]
    auth_rate_limit_per_minute: int = 20
    redis_url: str | None = None

    def validate_for_environment(self) -> None:
        if self.environment != "development" and self.secret_key.startswith("dev-only"):
            raise RuntimeError("SECRET_KEY must be set to a strong value outside development")


@lru_cache
def get_settings() -> Settings:
    return Settings()
