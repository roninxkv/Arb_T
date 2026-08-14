"""Stat Arb Lab: PCA factor extraction, Kalman-filter dynamic hedge
ratios, basket/cross-sectional hedge regression, and a cross-sectional
volatility relative-value scan (see ROADMAP.md Phase 8). Fetches data
through the provider abstraction and hands it to the pure `app/analytics`
functions — route handlers stay thin (ARCHITECTURE.md 3).
"""

from __future__ import annotations

from dataclasses import asdict
from datetime import date, timedelta

import pandas as pd

from app.analytics.basket import basket_hedge_ratios, basket_spread
from app.analytics.cointegration import adf_test
from app.analytics.kalman import kalman_hedge_ratio
from app.analytics.pca import pca_factors
from app.analytics.timeseries import simple_returns
from app.analytics.types import StatResult
from app.providers.base import MarketDataProvider
from app.schemas.pair_analysis import SeriesPoint, StatResultRead
from app.schemas.stat_arb import (
    BasketHedgeResponse,
    KalmanPoint,
    KalmanResponse,
    PCAFactorPoint,
    PCAResponse,
    VolRelativeValueEntry,
    VolRelativeValueResponse,
)
from app.services import volatility_service

DEFAULT_LOOKBACK_DAYS = 365


def _to_stat_result_read(r: StatResult) -> StatResultRead:
    return StatResultRead(**asdict(r))


def _closes(provider: MarketDataProvider, symbol: str, start: date, end: date) -> pd.Series:
    bars = provider.get_historical_bars(symbol, start, end)
    return pd.Series({b.ts: b.close for b in bars}).sort_index()


def run_pca(
    provider: MarketDataProvider,
    symbols: list[str],
    start: date,
    end: date,
    n_components: int | None = None,
) -> PCAResponse:
    symbols = sorted({s.strip().upper() for s in symbols if s.strip()})
    if len(symbols) < 2:
        raise ValueError("need at least 2 symbols for PCA")

    returns_by_symbol: dict[str, pd.Series] = {}
    warnings: list[str] = []
    for symbol in symbols:
        prices = _closes(provider, symbol, start, end)
        if prices.empty:
            warnings.append(f"{symbol}: no price data")
            continue
        returns_by_symbol[symbol] = simple_returns(prices)

    if len(returns_by_symbol) < 2:
        raise ValueError("fewer than 2 symbols had usable price data")

    returns_df = pd.DataFrame(returns_by_symbol)
    result = pca_factors(returns_df, n_components=n_components)

    factor_points = [
        PCAFactorPoint(ts=ts, values={col: float(result.factor_returns.loc[ts, col]) for col in result.factor_returns.columns})
        for ts in result.factor_returns.index
    ]

    return PCAResponse(
        symbols=result.symbols,
        n_components=result.n_components,
        explained_variance_ratio=result.explained_variance_ratio,
        cumulative_variance_ratio=result.cumulative_variance_ratio,
        loadings=result.loadings,
        factor_returns=factor_points,
        warnings=warnings,
    )


def run_kalman_hedge(
    provider: MarketDataProvider,
    symbol_a: str,
    symbol_b: str,
    start: date,
    end: date,
    delta: float = 1e-4,
    observation_variance: float = 1e-3,
) -> KalmanResponse:
    symbol_a, symbol_b = symbol_a.strip().upper(), symbol_b.strip().upper()
    a = _closes(provider, symbol_a, start, end)
    b = _closes(provider, symbol_b, start, end)
    if a.empty:
        raise ValueError(f"No price data for {symbol_a!r}")
    if b.empty:
        raise ValueError(f"No price data for {symbol_b!r}")

    result = kalman_hedge_ratio(a, b, delta=delta, observation_variance=observation_variance)

    points = [
        KalmanPoint(ts=ts, alpha=float(result.alpha.loc[ts]), beta=float(result.beta.loc[ts]), zscore=float(result.zscore.loc[ts]))
        for ts in result.beta.index
    ]

    return KalmanResponse(
        symbol_a=symbol_a,
        symbol_b=symbol_b,
        points=points,
        current_beta=float(result.beta.iloc[-1]),
        current_zscore=float(result.zscore.iloc[-1]),
        assumptions=[
            "[alpha, beta] follow a random walk; delta controls how fast they're allowed to drift",
            "observation noise variance is held constant over the sample",
        ],
    )


def run_basket_hedge(
    provider: MarketDataProvider,
    target_symbol: str,
    basket_symbols: list[str],
    start: date,
    end: date,
) -> BasketHedgeResponse:
    target_symbol = target_symbol.strip().upper()
    basket_symbols = [s.strip().upper() for s in basket_symbols]

    y = _closes(provider, target_symbol, start, end)
    if y.empty:
        raise ValueError(f"No price data for {target_symbol!r}")

    basket_series: dict[str, pd.Series] = {}
    warnings: list[str] = []
    for symbol in basket_symbols:
        prices = _closes(provider, symbol, start, end)
        if prices.empty:
            warnings.append(f"{symbol}: no price data, excluded from basket")
            continue
        basket_series[symbol] = prices

    if not basket_series:
        raise ValueError("no basket symbols had usable price data")

    basket_df = pd.DataFrame(basket_series)
    fit = basket_hedge_ratios(y, basket_df)
    spread_series = basket_spread(y, basket_df, fit.result["hedge_ratios"], fit.result["intercept"])

    stationarity: StatResult | None = None
    try:
        stationarity = adf_test(spread_series)
    except ValueError:
        warnings.append("not enough spread observations to test stationarity")

    return BasketHedgeResponse(
        target_symbol=target_symbol,
        basket_symbols=list(basket_series.keys()),
        fit=_to_stat_result_read(fit),
        spread=[SeriesPoint(ts=ts, value=float(v)) for ts, v in spread_series.items()],
        spread_stationarity=_to_stat_result_read(stationarity) if stationarity else None,
        warnings=warnings,
    )


def vol_relative_value_scan(
    provider: MarketDataProvider, symbols: list[str], as_of: date | None = None
) -> VolRelativeValueResponse:
    as_of = as_of or date.today()
    symbols = sorted({s.strip().upper() for s in symbols if s.strip()})
    if len(symbols) < 2:
        raise ValueError("need at least 2 symbols for a relative-value scan")

    results: list[VolRelativeValueEntry] = []
    skipped: list[str] = []
    for symbol in symbols:
        try:
            summary = volatility_service.summary(provider, symbol, as_of=as_of)
        except ValueError as exc:
            skipped.append(f"{symbol}: {exc}")
            continue
        results.append(
            VolRelativeValueEntry(
                symbol=symbol,
                current_iv=summary.current_iv,
                current_rv=summary.current_rv,
                iv_minus_rv=summary.current_iv - summary.current_rv,
                iv_percentile=summary.iv_percentile,
            )
        )

    results.sort(key=lambda r: r.iv_minus_rv)
    return VolRelativeValueResponse(universe=symbols, as_of=as_of, results=results, skipped=skipped)
