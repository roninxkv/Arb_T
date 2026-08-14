"""Deterministic synthetic data provider.

Used for local development and unit tests so the app runs with zero API
keys and tests never depend on network access or real market state.
"""

from __future__ import annotations

import math
from datetime import date, datetime, timedelta, timezone

from app.analytics.options import bs_price
from app.providers.base import Bar, NewsArticle, OptionContract, Quote, SymbolInfo, Timeframe

MOCK_RISK_FREE_RATE = 0.04
_EXPIRY_OFFSETS_DAYS = (30, 60, 90, 180)
_STRIKE_STEPS = range(-6, 7)

_HEADLINE_TEMPLATES = [
    "{symbol} shares trade {move} as markets digest broader sector activity",
    "{symbol} trades near ${price:.2f} amid {volume_desc} volume",
    "Analysts weigh in on {symbol} following recent price action",
    "{symbol} in focus as investors watch {name} for signs of momentum",
    "{symbol} closes {move} in a session driven by macro headlines",
]

_UNIVERSE: dict[str, str] = {
    "AAPL": "Apple Inc.",
    "MSFT": "Microsoft Corp.",
    "GOOGL": "Alphabet Inc.",
    "SPY": "SPDR S&P 500 ETF Trust",
    "QQQ": "Invesco QQQ Trust",
    "KO": "The Coca-Cola Company",
    "PEP": "PepsiCo, Inc.",
    "XOM": "Exxon Mobil Corporation",
    "CVX": "Chevron Corporation",
}


def _seed_from_symbol(symbol: str) -> int:
    return sum(ord(c) for c in symbol)


def _next_friday(d: date) -> date:
    days_ahead = (4 - d.weekday()) % 7  # Monday=0 ... Friday=4
    return d + timedelta(days=days_ahead)


def _synthetic_iv(seed: int, spot: float, strike: float, years: float) -> float:
    """Deterministic IV surface: a per-symbol base level, a convex smile,
    a negative (equity-like) skew, and a small term-structure wobble.
    """
    base_iv = 0.18 + (seed % 15) / 100
    log_moneyness = math.log(strike / spot)
    smile = 0.35 * log_moneyness**2
    skew = -0.12 * log_moneyness  # strikes below spot (puts) get richer IV
    term = 0.05 * math.sqrt(min(years, 2.0)) * math.sin(seed * 0.01)
    return max(0.05, base_iv + smile + skew + term)


class MockProvider:
    name = "mock"

    def get_historical_bars(
        self, symbol: str, start: date, end: date, timeframe: Timeframe = "1d"
    ) -> list[Bar]:
        if timeframe != "1d":
            # Phase 1 only supports daily bars from the mock provider.
            return []

        seed = _seed_from_symbol(symbol.upper())
        base_price = 50 + (seed % 200)
        bars: list[Bar] = []

        current = start
        px = float(base_price)
        day_index = 0
        while current <= end:
            if current.weekday() < 5:  # skip weekends
                # deterministic pseudo-random walk driven by symbol + day index
                drift = math.sin((seed + day_index) * 0.13) * 0.6
                px = max(1.0, px + drift)
                open_ = px - abs(math.sin(day_index)) * 0.2
                close = px
                high = max(open_, close) + abs(math.cos(day_index)) * 0.3
                low = min(open_, close) - abs(math.cos(day_index)) * 0.3
                volume = 1_000_000 + (seed * 37 + day_index * 911) % 5_000_000
                bars.append(
                    Bar(
                        ts=datetime(
                            current.year, current.month, current.day, tzinfo=timezone.utc
                        ),
                        open=round(open_, 4),
                        high=round(high, 4),
                        low=round(low, 4),
                        close=round(close, 4),
                        volume=volume,
                        source=self.name,
                    )
                )
                day_index += 1
            current += timedelta(days=1)

        return bars

    def search_symbols(self, query: str) -> list[SymbolInfo]:
        q = query.strip().upper()
        if not q:
            return []
        results = [
            SymbolInfo(symbol=sym, name=name)
            for sym, name in _UNIVERSE.items()
            if q in sym or q.lower() in name.lower()
        ]
        return results[:20]

    def get_latest_quote(self, symbol: str) -> Quote | None:
        today = date.today()
        bars = self.get_historical_bars(symbol, today - timedelta(days=7), today)
        if not bars:
            return None
        last = bars[-1]
        return Quote(symbol=symbol.upper(), price=last.close, ts=last.ts, source=self.name)

    def get_option_chain(
        self,
        symbol: str,
        as_of: date | None = None,
        expirations: list[date] | None = None,
    ) -> list[OptionContract]:
        """Deterministic synthetic option chain: strikes around the mock
        spot price, with a symbol-specific implied-vol surface that has a
        realistic smile (higher IV away from the money), downside skew
        (puts trade richer than calls), and a mild term structure — built
        purely from `symbol` + `as_of` so it's reproducible, not fetched
        from any real market (see PROJECT_SPEC.md 5.1: never fabricate
        data — this is clearly-labeled synthetic data, same as
        `get_historical_bars`).
        """
        symbol = symbol.upper()
        as_of = as_of or date.today()
        spot = self._spot_price(symbol, as_of)
        if spot is None:
            return []

        expiries = expirations or [_next_friday(as_of + timedelta(days=n)) for n in _EXPIRY_OFFSETS_DAYS]
        seed = _seed_from_symbol(symbol)
        strike_step = max(1.0, round(spot * 0.025))
        strikes = [round(spot + strike_step * k, 2) for k in _STRIKE_STEPS]

        contracts: list[OptionContract] = []
        for expiration in expiries:
            years = max((expiration - as_of).days, 1) / 365
            for strike in strikes:
                if strike <= 0:
                    continue
                for option_type in ("call", "put"):
                    vol = _synthetic_iv(seed, spot, strike, years)
                    theo = bs_price(spot, strike, years, MOCK_RISK_FREE_RATE, vol, option_type)
                    moneyness_pct = abs(strike - spot) / spot
                    spread_pct = 0.02 + 0.08 * moneyness_pct
                    half_spread = max(0.01, theo * spread_pct / 2)
                    liquidity = math.exp(-3 * moneyness_pct)
                    volume = max(0, int(500 * liquidity + (seed * 7) % 50))
                    open_interest = max(0, int(3000 * liquidity + (seed * 13) % 200))

                    contracts.append(
                        OptionContract(
                            symbol=symbol,
                            expiration=expiration,
                            strike=strike,
                            option_type=option_type,
                            bid=round(max(0.0, theo - half_spread), 2),
                            ask=round(theo + half_spread, 2),
                            last=round(theo, 2),
                            volume=volume,
                            open_interest=open_interest,
                            source=self.name,
                        )
                    )
        return contracts

    def get_news(
        self, symbols: list[str], since: date | None = None, limit: int = 50
    ) -> list[NewsArticle]:
        """Deterministic synthetic headlines tied to that day's mock price
        action (same generator as `get_historical_bars`) — clearly labeled
        mock data, not real news (see PROJECT_SPEC.md 5.1: never fabricate
        data, and never present synthetic content as real).
        """
        since = since or (date.today() - timedelta(days=14))
        today = date.today()
        articles: list[NewsArticle] = []

        for raw_symbol in symbols:
            symbol = raw_symbol.upper()
            name = _UNIVERSE.get(symbol, symbol)
            bars = self.get_historical_bars(symbol, since - timedelta(days=5), today)
            if not bars:
                continue
            seed = _seed_from_symbol(symbol)
            prev_close: float | None = None
            for i, bar in enumerate(bars):
                bar_date = bar.ts.date()
                if bar_date < since:
                    prev_close = bar.close
                    continue
                if (seed + i) % 3 != 0:
                    prev_close = bar.close
                    continue

                ret = (bar.close - prev_close) / prev_close if prev_close else 0.0
                template_idx = (seed + i) % len(_HEADLINE_TEMPLATES)
                template = _HEADLINE_TEMPLATES[template_idx]
                move = "higher" if ret > 0.005 else "lower" if ret < -0.005 else "roughly flat"
                volume_desc = "elevated" if bar.volume and bar.volume > 3_000_000 else "typical"
                headline = template.format(symbol=symbol, price=bar.close, move=move, volume_desc=volume_desc, name=name)
                sentiment = round(max(-1.0, min(1.0, ret * 20)), 3)
                summary = (
                    f"{symbol} closed at ${bar.close:.2f} on {bar_date.isoformat()}, "
                    f"{move} versus the prior session."
                )
                url = f"https://mock.invalid/news/{symbol.lower()}/{bar_date.isoformat()}-{template_idx}"

                articles.append(
                    NewsArticle(
                        headline=headline,
                        source=self.name,
                        published_at=bar.ts,
                        tickers=[symbol],
                        url=url,
                        summary=summary,
                        sentiment=sentiment,
                    )
                )
                prev_close = bar.close

        articles.sort(key=lambda a: a.published_at, reverse=True)
        return articles[:limit]

    def _spot_price(self, symbol: str, as_of: date) -> float | None:
        bars = self.get_historical_bars(symbol, as_of - timedelta(days=10), as_of)
        if not bars:
            return None
        return bars[-1].close
