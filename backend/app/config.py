from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Krushna Driving School ERP"
    environment: str = "development"
    database_url: str = "postgresql+asyncpg://krushna:krushna@db:5432/krushna_erp"
    jwt_secret: str
    access_token_minutes: int = 30
    refresh_token_days: int = 14
    allowed_origins: str = "http://localhost:5173,http://localhost"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def origins(self) -> list[str]:
        return [item.strip() for item in self.allowed_origins.split(",")]


@lru_cache
def get_settings() -> Settings:
    return Settings()

