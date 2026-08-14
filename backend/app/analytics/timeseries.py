"""Returns, moving averages, and volatility. Pure functions over pandas
Series — no DB/HTTP side effects (see ARCHITECTURE.md 3).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from app.analytics._utils import as_series


def simple_returns(prices: pd.Series | list[float]) -> pd.Series:
    prices = as_series(prices)
    return prices.pct_change().dropna()


def log_returns(prices: pd.Series | list[float]) -> pd.Series:
    prices = as_series(prices)
    return np.log(prices / prices.shift(1)).dropna()


def moving_average(series: pd.Series | list[float], window: int) -> pd.Series:
    if window < 1:
        raise ValueError("window must be >= 1")
    return as_series(series).rolling(window=window).mean().dropna()


def ema(series: pd.Series | list[float], span: int) -> pd.Series:
    if span < 1:
        raise ValueError("span must be >= 1")
    return as_series(series).ewm(span=span, adjust=False).mean()


def rolling_std(series: pd.Series | list[float], window: int) -> pd.Series:
    if window < 2:
        raise ValueError("window must be >= 2")
    return as_series(series).rolling(window=window).std().dropna()


def realized_volatility(
    prices: pd.Series | list[float],
    window: int,
    annualize: bool = True,
    periods_per_year: int = 252,
) -> pd.Series:
    """Rolling realized volatility (std-dev of log returns), optionally
    annualized by sqrt(periods_per_year).
    """
    rets = log_returns(prices)
    vol = rolling_std(rets, window)
    return vol * np.sqrt(periods_per_year) if annualize else vol
