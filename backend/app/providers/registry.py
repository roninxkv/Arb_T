from functools import lru_cache

from app.config import get_settings
from app.providers.base import MarketDataProvider
from app.providers.mock_provider import MockProvider


@lru_cache
def get_provider() -> MarketDataProvider:
    settings = get_settings()
    provider_name = settings.market_data_provider.lower()

    if provider_name == "mock":
        return MockProvider()

    if provider_name == "alpaca":
        from app.providers.alpaca_provider import AlpacaProvider

        return AlpacaProvider()

    raise ValueError(f"Unknown MARKET_DATA_PROVIDER: {provider_name!r}")
