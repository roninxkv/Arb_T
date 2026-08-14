"""Internal helpers shared across analytics modules. Not part of the public
analytics API — import from the specific module instead.
"""

from __future__ import annotations

import pandas as pd


def as_series(values: pd.Series | list[float]) -> pd.Series:
    return values if isinstance(values, pd.Series) else pd.Series(values)


def align_series(a: pd.Series | list[float], b: pd.Series | list[float]) -> tuple[pd.Series, pd.Series]:
    """Inner-join two series on their index and drop rows with any NaN.

    Raises ValueError if fewer than 2 overlapping observations remain, since
    no downstream statistic (correlation, regression, ...) is meaningful
    below that.
    """
    a, b = as_series(a), as_series(b)
    df = pd.concat([a.rename("a"), b.rename("b")], axis=1, join="inner").dropna()
    if len(df) < 2:
        raise ValueError("need at least 2 overlapping, non-NaN observations")
    return df["a"], df["b"]
