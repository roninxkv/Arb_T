"""Orchestrates a pair analysis: pulls aligned price history through the
provider abstraction and hands it to the pure `app/analytics` functions.
Route handlers stay thin — this is where the "fetch then compute" glue
lives (see ARCHITECTURE.md 3).
"""

from __future__ import annotations

from dataclasses import asdict
from datetime import date

import pandas as pd

from app.analytics.cointegration import adf_test, engle_granger_cointegration, half_life
from app.analytics.correlation import correlation, rolling_correlation
from app.analytics.spread import rolling_hedge_ratio, spread, static_hedge_ratio, zscore
from app.analytics.types import StatResult
from app.providers.base import MarketDataProvider
from app.schemas.pair_analysis import (
    PairAnalysisResponse,
    PricePoint,
    SeriesPoint,
    StatResultRead,
)


def _to_stat_result_read(r: StatResult) -> StatResultRead:
    return StatResultRead(**asdict(r))


def _to_series_points(series: pd.Series) -> list[SeriesPoint]:
    return [SeriesPoint(ts=ts, value=float(v)) for ts, v in series.items()]


def _to_price_points(series: pd.Series) -> list[PricePoint]:
    return [PricePoint(ts=ts, close=float(v)) for ts, v in series.items()]


def _closes_by_ts(bars) -> pd.Series:
    return pd.Series({b.ts: b.close for b in bars}).sort_index()


def analyze_pair(
    provider: MarketDataProvider,
    symbol_a: str,
    symbol_b: str,
    start: date,
    end: date,
    window: int = 30,
) -> PairAnalysisResponse:
    bars_a = provider.get_historical_bars(symbol_a, start, end)
    bars_b = provider.get_historical_bars(symbol_b, start, end)
    if not bars_a:
        raise ValueError(f"No price data for {symbol_a!r}")
    if not bars_b:
        raise ValueError(f"No price data for {symbol_b!r}")

    series_a, series_b = _closes_by_ts(bars_a), _closes_by_ts(bars_b)
    aligned = pd.concat(
        [series_a.rename("a"), series_b.rename("b")], axis=1, join="inner"
    ).dropna()
    if len(aligned) < max(window, 20):
        raise ValueError(
            f"only {len(aligned)} overlapping bars for {symbol_a!r}/{symbol_b!r}; "
            f"need at least {max(window, 20)}"
        )
    a, b = aligned["a"], aligned["b"]

    hedge_ratio = static_hedge_ratio(a, b)
    spread_series = spread(a, b, hedge_ratio)

    warnings: list[str] = []
    if len(aligned) < window * 2:
        warnings.append(
            f"only {len(aligned)} overlapping bars; rolling stats (window={window}) "
            "have a short effective history"
        )

    return PairAnalysisResponse(
        symbol_a=symbol_a.upper(),
        symbol_b=symbol_b.upper(),
        start=start,
        end=end,
        window=window,
        prices_a=_to_price_points(a),
        prices_b=_to_price_points(b),
        correlation=correlation(a, b),
        rolling_correlation=_to_series_points(rolling_correlation(a, b, window)),
        hedge_ratio=hedge_ratio,
        rolling_hedge_ratio=_to_series_points(rolling_hedge_ratio(a, b, window)),
        spread=_to_series_points(spread_series),
        zscore=_to_series_points(zscore(spread_series, window)),
        cointegration=_to_stat_result_read(engle_granger_cointegration(a, b)),
        adf_on_spread=_to_stat_result_read(adf_test(spread_series)),
        half_life=_to_stat_result_read(half_life(spread_series)),
        warnings=warnings,
    )
