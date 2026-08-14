from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All configuration comes from environment variables / .env.
    Never hardcode credentials here.
    """

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = (
        "postgresql+psycopg://quant:quant@localhost:5432/quant_research"
    )

    market_data_provider: str = "mock"  # mock | alpaca | massive
    alpaca_api_key: str | None = None
    alpaca_api_secret: str | None = None
    alpaca_base_url: str = "https://paper-api.alpaca.markets"

    cors_origins: list[str] = ["http://localhost:3000"]

    ai_explainer: str = "template"  # template | anthropic
    anthropic_api_key: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
