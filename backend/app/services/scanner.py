"""Pair scanner: sweeps a universe of symbols, computes correlation/
cointegration/hedge-ratio/spread/z-score/half-life/ADF/rolling-stability
for every pair, and ranks candidates (see PROJECT_SPEC.md 5.3). Fetches
data through the provider abstraction and hands the numbers to the pure
`app/analytics` functions — route handlers stay thin (ARCHITECTURE.md 3).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from itertools import combinations

import pandas as pd

from app.analytics.cointegration import adf_test, engle_granger_cointegration, half_life
from app.analytics.correlation import correlation, rolling_correlation
from app.analytics.spread import spread, static_hedge_ratio, zscore
from app.providers.base import MarketDataProvider
from app.schemas.scan import PairScanResult

MIN_BARS = 40


@dataclass
class ScanOutcome:
    results: list[PairScanResult]
    skipped: list[str]


def _closes_by_ts(bars) -> pd.Series:
    return pd.Series({b.ts: b.close for b in bars}).sort_index()


def _scan_pair(
    a: pd.Series, b: pd.Series, symbol_a: str, symbol_b: str, window: int
) -> PairScanResult:
    hedge_ratio = static_hedge_ratio(a, b)
    spread_series = spread(a, b, hedge_ratio)

    coint = engle_granger_cointegration(a, b)
    adf = adf_test(spread_series)
    roll_corr = rolling_correlation(a, b, window)
    z = zscore(spread_series, window)

    try:
        hl = half_life(spread_series).result
    except ValueError:
        hl = None

    return PairScanResult(
        symbol_a=symbol_a,
        symbol_b=symbol_b,
        n_bars=len(a),
        correlation=correlation(a, b),
        rolling_correlation_stability=float(roll_corr.std()),
        hedge_ratio=hedge_ratio,
        is_cointegrated=coint.result,
        cointegration_p_value=coint.significance["p_value"],
        is_stationary_spread=adf.result,
        adf_p_value=adf.significance["p_value"],
        current_zscore=float(z.iloc[-1]),
        max_abs_zscore=float(z.abs().max()),
        half_life=hl,
    )


def scan_universe(
    provider: MarketDataProvider,
    symbols: list[str],
    start: date,
    end: date,
    window: int = 30,
) -> ScanOutcome:
    symbols = sorted({s.strip().upper() for s in symbols if s.strip()})
    if len(symbols) < 2:
        raise ValueError("universe must contain at least 2 distinct symbols")

    price_by_symbol: dict[str, pd.Series] = {}
    skipped: list[str] = []
    for symbol in symbols:
        bars = provider.get_historical_bars(symbol, start, end)
        if not bars:
            skipped.append(f"{symbol}: no price data")
            continue
        price_by_symbol[symbol] = _closes_by_ts(bars)

    results: list[PairScanResult] = []
    for symbol_a, symbol_b in combinations(sorted(price_by_symbol), 2):
        a_raw, b_raw = price_by_symbol[symbol_a], price_by_symbol[symbol_b]
        aligned = pd.concat([a_raw.rename("a"), b_raw.rename("b")], axis=1, join="inner").dropna()
        if len(aligned) < max(window * 2, MIN_BARS):
            skipped.append(
                f"{symbol_a}/{symbol_b}: only {len(aligned)} overlapping bars, need "
                f"{max(window * 2, MIN_BARS)}"
            )
            continue
        results.append(_scan_pair(aligned["a"], aligned["b"], symbol_a, symbol_b, window))

    results.sort(key=lambda r: (not r.is_cointegrated, r.cointegration_p_value))
    return ScanOutcome(results=results, skipped=skipped)
