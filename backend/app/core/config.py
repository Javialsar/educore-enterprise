from functools import lru_cache
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "EduCore AI API"
    app_version: str = "1.9.0"
    environment: str = "development"
    database_url: str = "sqlite:///./educore.db"
    secret_key: str = "change-me-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    cors_origins: list[str] = ["http://localhost:5173"]
    log_level: str = "INFO"
    enable_docs: bool = True

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_origins(cls, value):
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    def validate_runtime(self) -> None:
        if self.environment.lower() == "production":
            if self.secret_key in {"change-me-in-production", "development-only-change-me"} or len(self.secret_key) < 32:
                raise RuntimeError("SECRET_KEY debe tener al menos 32 caracteres en producción")
            if "*" in self.cors_origins:
                raise RuntimeError("CORS_ORIGINS no puede contener '*' en producción")


@lru_cache
def get_settings() -> Settings:
    cfg = Settings()
    cfg.validate_runtime()
    return cfg


settings = get_settings()
