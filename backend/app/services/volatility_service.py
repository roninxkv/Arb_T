"""Volatility Lab orchestration: term structure, skew, IV-vs-RV/percentile/
rank/regime, and dispersion — fetches chains/bars through the provider and
hands the numbers to `app/analytics`. Route handlers stay thin
(ARCHITECTURE.md 3).

Event/earnings vol is intentionally not offered here — see
`app/analytics/vol_surface.py` module docstring.
"""

from __future__ import annotations

from dataclasses import asdict
from datetime import date, timedelta

import pandas as pd

from app.analytics.options import implied_volatility, moneyness
from app.analytics.timeseries import realized_volatility
from app.analytics.types import StatResult
from app.analytics.vol_surface import (
    dispersion_analysis,
    iv_percentile,
    iv_rank,
    iv_vs_rv,
    skew_slope,
    term_structure_slope,
    volatility_regime,
)
from app.providers.base import MarketDataProvider
from app.schemas.pair_analysis import StatResultRead
from app.schemas.volatility import (
    DispersionResponse,
    SkewResponse,
    SurfacePoint,
    TermStructureResponse,
    VolatilitySummaryResponse,
)
from app.services.options_service import DEFAULT_RATE, get_spot_price


def _to_stat_result_read(r: StatResult) -> StatResultRead:
    return StatResultRead(**asdict(r))

MIN_HISTORY_FOR_REGIME = 10


def _nearest_strike_call_iv(
    provider: MarketDataProvider, symbol: str, as_of: date, spot: float, expiration: date, rate: float
) -> float | None:
    chain = provider.get_option_chain(symbol, as_of=as_of, expirations=[expiration])
    calls = [c for c in chain if c.option_type == "call"]
    if not calls:
        return None
    atm = min(calls, key=lambda c: abs(c.strike - spot))
    mid = (atm.bid + atm.ask) / 2
    years = max((expiration - as_of).days, 1) / 365
    try:
        return implied_volatility(mid, spot, atm.strike, years, rate, "call")
    except ValueError:
        return None


def term_structure(
    provider: MarketDataProvider, symbol: str, as_of: date | None = None, rate: float = DEFAULT_RATE
) -> TermStructureResponse:
    symbol = symbol.strip().upper()
    as_of = as_of or date.today()
    spot = get_spot_price(provider, symbol, as_of)

    raw_chain = provider.get_option_chain(symbol, as_of=as_of)
    if not raw_chain:
        raise ValueError(f"No option chain available for {symbol!r} as of {as_of}")
    expirations = sorted({c.expiration for c in raw_chain})

    points: list[tuple[float, float]] = []
    for expiration in expirations:
        iv = _nearest_strike_call_iv(provider, symbol, as_of, spot, expiration, rate)
        if iv is not None:
            years = max((expiration - as_of).days, 1) / 365
            points.append((years, iv))

    if len(points) < 2:
        raise ValueError("need at least 2 expirations with solvable ATM IV to fit a term structure")

    years_list, iv_list = zip(*points)
    fit = term_structure_slope(list(years_list), list(iv_list))

    return TermStructureResponse(
        symbol=symbol,
        as_of=as_of,
        points=[SurfacePoint(x=y, y=v) for y, v in points],
        fit=_to_stat_result_read(fit),
    )


def skew(
    provider: MarketDataProvider,
    symbol: str,
    expiration: date,
    as_of: date | None = None,
    rate: float = DEFAULT_RATE,
) -> SkewResponse:
    symbol = symbol.strip().upper()
    as_of = as_of or date.today()
    spot = get_spot_price(provider, symbol, as_of)

    raw_chain = provider.get_option_chain(symbol, as_of=as_of, expirations=[expiration])
    calls = [c for c in raw_chain if c.option_type == "call"]
    if not calls:
        raise ValueError(f"No calls found for {symbol!r} at expiration {expiration}")

    years = max((expiration - as_of).days, 1) / 365
    points: list[tuple[float, float]] = []
    for c in sorted(calls, key=lambda c: c.strike):
        mid = (c.bid + c.ask) / 2
        try:
            iv = implied_volatility(mid, spot, c.strike, years, rate, "call")
        except ValueError:
            continue
        points.append((moneyness(spot, c.strike), iv))

    if len(points) < 3:
        raise ValueError("need at least 3 strikes with solvable IV to fit a skew")

    log_m, iv_list = zip(*points)
    fit = skew_slope(list(log_m), list(iv_list))

    return SkewResponse(
        symbol=symbol,
        expiration=expiration,
        as_of=as_of,
        points=[SurfacePoint(x=m, y=v) for m, v in points],
        fit=_to_stat_result_read(fit),
    )


def _historical_atm_iv(
    provider: MarketDataProvider, symbol: str, end: date, lookback_days: int, rate: float
) -> pd.Series:
    values: dict[date, float] = {}
    for offset in range(lookback_days):
        as_of = end - timedelta(days=offset)
        try:
            spot = get_spot_price(provider, symbol, as_of)
        except ValueError:
            continue
        chain = provider.get_option_chain(symbol, as_of=as_of)
        if not chain:
            continue
        nearest_expiration = min(c.expiration for c in chain)
        iv = _nearest_strike_call_iv(provider, symbol, as_of, spot, nearest_expiration, rate)
        if iv is not None:
            values[as_of] = iv
    if not values:
        raise ValueError(f"could not build an IV history for {symbol!r}")
    return pd.Series(values).sort_index()


def summary(
    provider: MarketDataProvider,
    symbol: str,
    as_of: date | None = None,
    rv_window: int = 30,
    iv_lookback_days: int = 60,
    rate: float = DEFAULT_RATE,
) -> VolatilitySummaryResponse:
    symbol = symbol.strip().upper()
    as_of = as_of or date.today()
    spot = get_spot_price(provider, symbol, as_of)

    raw_chain = provider.get_option_chain(symbol, as_of=as_of)
    if not raw_chain:
        raise ValueError(f"No option chain available for {symbol!r} as of {as_of}")
    nearest_expiration = min(c.expiration for c in raw_chain)
    current_iv = _nearest_strike_call_iv(provider, symbol, as_of, spot, nearest_expiration, rate)
    if current_iv is None:
        raise ValueError(f"could not solve a current ATM IV for {symbol!r}")

    bars = provider.get_historical_bars(symbol, as_of - timedelta(days=rv_window * 4), as_of)
    prices = pd.Series({b.ts: b.close for b in bars}).sort_index()
    rv_series = realized_volatility(prices, window=rv_window)
    if rv_series.empty:
        raise ValueError(f"not enough price history to compute realized volatility for {symbol!r}")
    current_rv = float(rv_series.iloc[-1])

    comparison = iv_vs_rv(current_iv, current_rv)

    warnings: list[str] = []
    hist_iv = _historical_atm_iv(provider, symbol, as_of, iv_lookback_days, rate)
    percentile = iv_percentile(current_iv, hist_iv)
    try:
        rank = iv_rank(current_iv, hist_iv)
    except ValueError:
        rank = None
        warnings.append("IV history has zero range; IV rank is undefined")

    regime = None
    if len(rv_series) >= MIN_HISTORY_FOR_REGIME:
        regime = volatility_regime(current_rv, rv_series)
    else:
        warnings.append(f"only {len(rv_series)} realized-vol observations; regime not classified")

    return VolatilitySummaryResponse(
        symbol=symbol,
        as_of=as_of,
        current_iv=current_iv,
        current_rv=current_rv,
        iv_vs_rv=comparison,
        iv_percentile=percentile,
        iv_rank=rank,
        regime=_to_stat_result_read(regime) if regime else None,
        warnings=warnings,
    )


def dispersion(
    provider: MarketDataProvider,
    index_symbol: str,
    component_symbols: list[str],
    weights: dict[str, float] | None = None,
    as_of: date | None = None,
    rate: float = DEFAULT_RATE,
) -> DispersionResponse:
    index_symbol = index_symbol.strip().upper()
    component_symbols = [s.strip().upper() for s in component_symbols]
    as_of = as_of or date.today()
    weights = weights or {s: 1.0 for s in component_symbols}
    if set(weights) != set(component_symbols):
        raise ValueError("weights must cover exactly the given component_symbols")

    def _atm_iv(symbol: str) -> float:
        spot = get_spot_price(provider, symbol, as_of)
        chain = provider.get_option_chain(symbol, as_of=as_of)
        if not chain:
            raise ValueError(f"No option chain available for {symbol!r} as of {as_of}")
        nearest_expiration = min(c.expiration for c in chain)
        iv = _nearest_strike_call_iv(provider, symbol, as_of, spot, nearest_expiration, rate)
        if iv is None:
            raise ValueError(f"could not solve an ATM IV for {symbol!r}")
        return iv

    index_iv = _atm_iv(index_symbol)
    component_ivs = {s: _atm_iv(s) for s in component_symbols}

    fit = dispersion_analysis(index_iv, component_ivs, weights)

    return DispersionResponse(
        index_symbol=index_symbol,
        component_symbols=component_symbols,
        weights=weights,
        fit=_to_stat_result_read(fit),
    )
