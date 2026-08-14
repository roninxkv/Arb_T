"""Hedge ratios, spread construction, and z-scores for pairs trading. Pure
functions — no DB/HTTP side effects (see ARCHITECTURE.md 3).

Convention: for a pair (y, x), the hedge ratio is the OLS slope of
y = hedge_ratio * x + intercept, and the spread is y - hedge_ratio * x
(intercept dropped — only the co-movement, not the price levels, matters
for mean-reversion trading).
"""

from __future__ import annotations

import pandas as pd

from app.analytics._utils import align_series
from app.analytics.regression import linear_regression, rolling_regression


def static_hedge_ratio(y: pd.Series | list[float], x: pd.Series | list[float]) -> float:
    return linear_regression(x, y).result["slope"]


def rolling_hedge_ratio(
    y: pd.Series | list[float], x: pd.Series | list[float], window: int
) -> pd.Series:
    return rolling_regression(x, y, window)["slope"].rename("hedge_ratio")


def spread(
    y: pd.Series | list[float],
    x: pd.Series | list[float],
    hedge_ratio: float | pd.Series,
) -> pd.Series:
    """spread = y - hedge_ratio * x. hedge_ratio may be a scalar (static) or
    a Series aligned/reindexed to (y, x) for a time-varying hedge ratio —
    rows where the hedge ratio is unavailable (e.g. rolling warm-up) are
    dropped.
    """
    y, x = align_series(y, x)
    if isinstance(hedge_ratio, pd.Series):
        df = pd.concat(
            [y.rename("y"), x.rename("x"), hedge_ratio.rename("hr")], axis=1, join="inner"
        ).dropna()
        return (df["y"] - df["hr"] * df["x"]).rename("spread")
    return (y - hedge_ratio * x).rename("spread")


def zscore(series: pd.Series | list[float], window: int | None = None) -> pd.Series:
    """Z-score of a series. With `window`, a rolling z-score (each point
    scored against the trailing `window` observations); without it, a
    full-sample z-score.
    """
    series = series if isinstance(series, pd.Series) else pd.Series(series)
    if window is None:
        std = series.std()
        if std == 0:
            raise ValueError("series has zero variance; z-score is undefined")
        return ((series - series.mean()) / std).rename("zscore")

    if window < 2:
        raise ValueError("window must be >= 2")
    mean = series.rolling(window=window).mean()
    std = series.rolling(window=window).std()
    return ((series - mean) / std).dropna().rename("zscore")
