"""Market data provider abstraction.

Nothing outside this package should import a provider SDK directly.
All access to external market data goes through `MarketDataProvider`.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Literal, Protocol

Timeframe = Literal["1d", "1h", "1m"]
OptionType = Literal["call", "put"]


@dataclass(frozen=True)
class Bar:
    ts: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int | None
    source: str


@dataclass(frozen=True)
class Quote:
    symbol: str
    price: float
    ts: datetime
    source: str


@dataclass(frozen=True)
class SymbolInfo:
    symbol: str
    name: str
    asset_class: str = "equity"
    exchange: str | None = None


@dataclass(frozen=True)
class OptionContract:
    symbol: str  # underlying symbol
    expiration: date
    strike: float
    option_type: OptionType
    bid: float
    ask: float
    last: float | None
    volume: int | None
    open_interest: int | None
    source: str


@dataclass(frozen=True)
class NewsArticle:
    headline: str
    source: str
    published_at: datetime
    tickers: list[str]
    url: str
    summary: str
    sentiment: float | None  # -1 (bearish) .. +1 (bullish), None if unavailable


class MarketDataProvider(Protocol):
    """Interface every concrete data provider must implement.

    Phase 1 only requires historical bars and symbol search. Fundamentals
    and economic data are added to this interface in the phases that need
    them.
    """

    name: str

    def get_historical_bars(
        self, symbol: str, start: date, end: date, timeframe: Timeframe = "1d"
    ) -> list[Bar]: ...

    def search_symbols(self, query: str) -> list[SymbolInfo]: ...

    def get_latest_quote(self, symbol: str) -> Quote | None: ...

    def get_option_chain(
        self, symbol: str, as_of: date | None = None, expirations: list[date] | None = None
    ) -> list[OptionContract]: ...

    def get_news(
        self, symbols: list[str], since: date | None = None, limit: int = 50
    ) -> list[NewsArticle]: ...
