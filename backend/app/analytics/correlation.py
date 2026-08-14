"""Correlation, covariance, and beta between two series. Pure functions —
no DB/HTTP side effects (see ARCHITECTURE.md 3).
"""

from __future__ import annotations

import pandas as pd

from app.analytics._utils import align_series


def correlation(a: pd.Series | list[float], b: pd.Series | list[float]) -> float:
    a, b = align_series(a, b)
    return float(a.corr(b))


def rolling_correlation(
    a: pd.Series | list[float], b: pd.Series | list[float], window: int
) -> pd.Series:
    if window < 2:
        raise ValueError("window must be >= 2")
    a, b = align_series(a, b)
    return a.rolling(window=window).corr(b).dropna()


def covariance(a: pd.Series | list[float], b: pd.Series | list[float]) -> float:
    a, b = align_series(a, b)
    return float(a.cov(b))


def beta(asset_returns: pd.Series | list[float], market_returns: pd.Series | list[float]) -> float:
    """OLS beta of an asset's returns against a market/benchmark's returns:
    cov(asset, market) / var(market).
    """
    asset, market = align_series(asset_returns, market_returns)
    market_var = market.var()
    if market_var == 0:
        raise ValueError("market_returns has zero variance; beta is undefined")
    return float(asset.cov(market) / market_var)
