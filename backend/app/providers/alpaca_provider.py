"""Alpaca market data provider — real historical bars, latest trade price,
and symbol search against Alpaca's Market Data API v2 / Trading API.
Requires ALPACA_API_KEY / ALPACA_API_SECRET env vars — never hardcode
credentials. Not required for the app to run (MockProvider is the default).

Written from the documented Alpaca API shapes; it has not been exercised
against a live account in this environment (no credentials/network access
here) — expect to debug small field-name mismatches the first time you run
it for real, and treat responses as unverified until you do.

get_option_chain / get_news are still stubs: options chains need a higher
Alpaca data entitlement and a materially different response shape, and
were left out rather than guessed at.
"""

from __future__ import annotations

from datetime import date, datetime, timezone

import httpx

from app.config import get_settings
from app.providers.base import Bar, NewsArticle, OptionContract, Quote, SymbolInfo, Timeframe

_DATA_BASE_URL = "https://data.alpaca.markets"
_TRADING_BASE_URL = "https://api.alpaca.markets"

_TIMEFRAME_MAP: dict[Timeframe, str] = {"1d": "1Day", "1h": "1Hour", "1m": "1Min"}


class AlpacaProvider:
    name = "alpaca"

    def __init__(self) -> None:
        settings = get_settings()
        if not settings.alpaca_api_key or not settings.alpaca_api_secret:
            raise RuntimeError(
                "ALPACA_API_KEY / ALPACA_API_SECRET must be set to use AlpacaProvider"
            )
        self._api_key = settings.alpaca_api_key
        self._api_secret = settings.alpaca_api_secret
        self._base_url = settings.alpaca_base_url
        self._assets_cache: list[SymbolInfo] | None = None

    @property
    def _headers(self) -> dict[str, str]:
        return {"APCA-API-KEY-ID": self._api_key, "APCA-API-SECRET-KEY": self._api_secret}

    def get_historical_bars(
        self, symbol: str, start: date, end: date, timeframe: Timeframe = "1d"
    ) -> list[Bar]:
        alpaca_timeframe = _TIMEFRAME_MAP.get(timeframe)
        if alpaca_timeframe is None:
            raise ValueError(f"unsupported timeframe for AlpacaProvider: {timeframe!r}")

        bars: list[Bar] = []
        page_token: str | None = None
        with httpx.Client(base_url=_DATA_BASE_URL, headers=self._headers, timeout=15.0) as client:
            while True:
                params = {
                    "timeframe": alpaca_timeframe,
                    "start": start.isoformat(),
                    "end": end.isoformat(),
                    "adjustment": "raw",
                    "feed": "iex",  # free-tier data feed; switch to "sip" if your plan includes it
                    "limit": 10000,
                }
                if page_token:
                    params["page_token"] = page_token
                resp = client.get(f"/v2/stocks/{symbol.upper()}/bars", params=params)
                resp.raise_for_status()
                payload = resp.json()

                for raw_bar in payload.get("bars") or []:
                    bars.append(
                        Bar(
                            ts=datetime.fromisoformat(raw_bar["t"].replace("Z", "+00:00")),
                            open=float(raw_bar["o"]),
                            high=float(raw_bar["h"]),
                            low=float(raw_bar["l"]),
                            close=float(raw_bar["c"]),
                            volume=int(raw_bar["v"]) if raw_bar.get("v") is not None else None,
                            source=self.name,
                        )
                    )

                page_token = payload.get("next_page_token")
                if not page_token:
                    break

        return bars

    def get_latest_quote(self, symbol: str) -> Quote | None:
        symbol = symbol.upper()
        with httpx.Client(base_url=_DATA_BASE_URL, headers=self._headers, timeout=15.0) as client:
            resp = client.get(f"/v2/stocks/{symbol}/trades/latest", params={"feed": "iex"})
            if resp.status_code == 404:
                return None
            resp.raise_for_status()
            trade = resp.json().get("trade")
            if not trade:
                return None
            return Quote(
                symbol=symbol,
                price=float(trade["p"]),
                ts=datetime.fromisoformat(trade["t"].replace("Z", "+00:00")),
                source=self.name,
            )

    def search_symbols(self, query: str) -> list[SymbolInfo]:
        query = query.strip().upper()
        if not query:
            return []

        if self._assets_cache is None:
            with httpx.Client(base_url=_TRADING_BASE_URL, headers=self._headers, timeout=15.0) as client:
                resp = client.get("/v2/assets", params={"status": "active", "asset_class": "us_equity"})
                resp.raise_for_status()
                self._assets_cache = [
                    SymbolInfo(
                        symbol=a["symbol"],
                        name=a.get("name") or a["symbol"],
                        asset_class="etf" if a.get("attributes") and "etf" in a["attributes"] else "equity",
                        exchange=a.get("exchange"),
                    )
                    for a in resp.json()
                    if a.get("tradable")
                ]

        results = [
            a for a in self._assets_cache if query in a.symbol or query.lower() in a.name.lower()
        ]
        return results[:20]

    def get_option_chain(
        self, symbol: str, as_of: date | None = None, expirations: list[date] | None = None
    ) -> list[OptionContract]:
        raise NotImplementedError(
            "AlpacaProvider.get_option_chain is not implemented — options chains need a "
            "higher Alpaca data entitlement and a different response shape than bars/quotes."
        )

    def get_news(
        self, symbols: list[str], since: date | None = None, limit: int = 50
    ) -> list[NewsArticle]:
        params: dict[str, object] = {"symbols": ",".join(s.upper() for s in symbols), "limit": min(limit, 50)}
        if since:
            params["start"] = datetime(since.year, since.month, since.day, tzinfo=timezone.utc).isoformat()

        with httpx.Client(base_url=_DATA_BASE_URL, headers=self._headers, timeout=15.0) as client:
            resp = client.get("/v1beta1/news", params=params)
            resp.raise_for_status()
            payload = resp.json()

        return [
            NewsArticle(
                headline=item["headline"],
                source=item.get("source", "alpaca"),
                published_at=datetime.fromisoformat(item["created_at"].replace("Z", "+00:00")),
                tickers=item.get("symbols", []),
                url=item.get("url", ""),
                summary=item.get("summary", ""),
                sentiment=None,  # Alpaca's news feed doesn't include a sentiment score
            )
            for item in payload.get("news") or []
        ]
