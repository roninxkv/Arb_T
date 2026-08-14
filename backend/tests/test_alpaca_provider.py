"""Tests AlpacaProvider's request/response parsing against a fake HTTP
transport (httpx.MockTransport) — no real network access or credentials
needed. This verifies the parsing logic matches Alpaca's documented
response shapes; it does not prove the live API still returns exactly
this shape (see the module docstring in alpaca_provider.py).
"""

from datetime import date

import httpx
import pytest

from app.providers.alpaca_provider import AlpacaProvider


@pytest.fixture
def provider(monkeypatch):
    monkeypatch.setenv("ALPACA_API_KEY", "test-key")
    monkeypatch.setenv("ALPACA_API_SECRET", "test-secret")
    from app.config import get_settings

    get_settings.cache_clear()
    yield AlpacaProvider()
    get_settings.cache_clear()


def _install_transport(monkeypatch, handler):
    original_init = httpx.Client.__init__

    def _client_init(self, *args, **kwargs):
        kwargs["transport"] = httpx.MockTransport(handler)
        original_init(self, *args, **kwargs)

    monkeypatch.setattr(httpx.Client, "__init__", _client_init)


def test_missing_credentials_raises(monkeypatch):
    monkeypatch.delenv("ALPACA_API_KEY", raising=False)
    monkeypatch.delenv("ALPACA_API_SECRET", raising=False)
    from app.config import get_settings

    get_settings.cache_clear()
    with pytest.raises(RuntimeError):
        AlpacaProvider()
    get_settings.cache_clear()


def test_get_historical_bars_parses_single_page(provider, monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["APCA-API-KEY-ID"] == "test-key"
        return httpx.Response(
            200,
            json={
                "bars": [
                    {"t": "2024-01-02T05:00:00Z", "o": 100.0, "h": 101.0, "l": 99.0, "c": 100.5, "v": 1000},
                ],
                "next_page_token": None,
            },
        )

    _install_transport(monkeypatch, handler)
    bars = provider.get_historical_bars("AAPL", date(2024, 1, 1), date(2024, 1, 3))
    assert len(bars) == 1
    assert bars[0].close == 100.5
    assert bars[0].source == "alpaca"


def test_get_historical_bars_follows_pagination(provider, monkeypatch):
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.params.get("page_token"))
        if request.url.params.get("page_token") is None:
            return httpx.Response(
                200,
                json={
                    "bars": [{"t": "2024-01-02T05:00:00Z", "o": 1, "h": 1, "l": 1, "c": 1, "v": 1}],
                    "next_page_token": "abc",
                },
            )
        return httpx.Response(
            200,
            json={
                "bars": [{"t": "2024-01-03T05:00:00Z", "o": 2, "h": 2, "l": 2, "c": 2, "v": 2}],
                "next_page_token": None,
            },
        )

    _install_transport(monkeypatch, handler)
    bars = provider.get_historical_bars("AAPL", date(2024, 1, 1), date(2024, 1, 5))
    assert len(bars) == 2
    assert calls == [None, "abc"]


def test_get_latest_quote_parses_trade(provider, monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"trade": {"p": 123.45, "t": "2024-01-02T05:00:00Z"}})

    _install_transport(monkeypatch, handler)
    quote = provider.get_latest_quote("AAPL")
    assert quote is not None
    assert quote.price == 123.45
    assert quote.symbol == "AAPL"


def test_get_latest_quote_returns_none_on_404(provider, monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, json={"message": "not found"})

    _install_transport(monkeypatch, handler)
    assert provider.get_latest_quote("ZZZZ") is None


def test_get_historical_bars_raises_on_http_error(provider, monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"message": "server error"})

    _install_transport(monkeypatch, handler)
    with pytest.raises(httpx.HTTPStatusError):
        provider.get_historical_bars("AAPL", date(2024, 1, 1), date(2024, 1, 3))


def test_search_symbols_filters_and_caches(provider, monkeypatch):
    call_count = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal call_count
        call_count += 1
        return httpx.Response(
            200,
            json=[
                {"symbol": "AAPL", "name": "Apple Inc.", "tradable": True, "exchange": "NASDAQ", "attributes": []},
                {"symbol": "MSFT", "name": "Microsoft Corp.", "tradable": True, "exchange": "NASDAQ", "attributes": []},
                {"symbol": "DEAD", "name": "Delisted Co.", "tradable": False, "exchange": "NASDAQ", "attributes": []},
            ],
        )

    _install_transport(monkeypatch, handler)
    results = provider.search_symbols("AAPL")
    assert [r.symbol for r in results] == ["AAPL"]

    # second call should use the cached asset list, not hit the transport again
    provider.search_symbols("MSFT")
    assert call_count == 1


def test_search_symbols_empty_query_returns_empty(provider):
    assert provider.search_symbols("") == []


def test_get_news_parses_articles(provider, monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "news": [
                    {
                        "headline": "Apple announces something",
                        "source": "benzinga",
                        "created_at": "2024-01-02T05:00:00Z",
                        "symbols": ["AAPL"],
                        "url": "https://example.com/a",
                        "summary": "summary text",
                    }
                ]
            },
        )

    _install_transport(monkeypatch, handler)
    articles = provider.get_news(["AAPL"])
    assert len(articles) == 1
    assert articles[0].headline == "Apple announces something"
    assert articles[0].sentiment is None


def test_get_option_chain_not_implemented(provider):
    with pytest.raises(NotImplementedError):
        provider.get_option_chain("AAPL")
