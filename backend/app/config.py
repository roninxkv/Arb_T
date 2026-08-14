from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All configuration comes from environment variables / .env.
    Never hardcode credentials here.
    """

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = (
        "postgresql+psycopg://quant:quant@localhost:5432/quant_research"
    )

    @field_validator("database_url")
    @classmethod
    def _use_psycopg3_driver(cls, v: str) -> str:
        """Hosted Postgres providers (Render, Heroku-style, etc.) generally
        hand back a bare `postgresql://` or legacy `postgres://` connection
        string. SQLAlchemy's default driver for either is psycopg2, which
        this project doesn't install (we use psycopg3, `psycopg[binary]`
        in requirements.txt) — so without this, connecting would fail with
        a missing-driver error. Force the `+psycopg` (v3) dialect regardless
        of what scheme was provided.
        """
        if v.startswith("postgresql+psycopg://") or v.startswith("postgresql+psycopg2://"):
            return v
        if v.startswith("postgres://"):
            return "postgresql+psycopg://" + v[len("postgres://") :]
        if v.startswith("postgresql://"):
            return "postgresql+psycopg://" + v[len("postgresql://") :]
        return v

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
