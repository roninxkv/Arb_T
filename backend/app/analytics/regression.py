"""Linear/rolling regression and residual analysis between two series.
Pure functions — no DB/HTTP side effects (see ARCHITECTURE.md 3).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats as scipy_stats

from app.analytics._utils import align_series
from app.analytics.types import StatResult

ALPHA = 0.05


def linear_regression(x: pd.Series | list[float], y: pd.Series | list[float]) -> StatResult:
    """OLS regression of y on x: y = slope * x + intercept."""
    x, y = align_series(x, y)
    n = len(x)
    reg = scipy_stats.linregress(x.to_numpy(), y.to_numpy())
    r_squared = reg.rvalue**2
    is_significant = reg.pvalue < ALPHA

    warnings: list[str] = []
    if n < 30:
        warnings.append(f"small sample size (n={n}); estimates may be unstable")

    return StatResult(
        result={"slope": float(reg.slope), "intercept": float(reg.intercept)},
        interpretation=(
            f"y = {reg.slope:.4f} * x + {reg.intercept:.4f} "
            f"(R²={r_squared:.3f}); the slope is "
            f"{'statistically significant' if is_significant else 'not statistically significant'} "
            f"at the {ALPHA:.0%} level."
        ),
        statistics={
            "r_value": float(reg.rvalue),
            "r_squared": float(r_squared),
            "stderr": float(reg.stderr),
            "intercept_stderr": float(reg.intercept_stderr),
            "n": n,
        },
        significance={
            "p_value": float(reg.pvalue),
            "alpha": ALPHA,
            "is_significant": bool(is_significant),
        },
        warnings=warnings,
        assumptions=[
            "relationship between x and y is linear",
            "residuals are independent and approximately homoscedastic",
            "x and y are simultaneously observed, aligned, non-NaN pairs",
        ],
    )


def rolling_regression(
    x: pd.Series | list[float], y: pd.Series | list[float], window: int
) -> pd.DataFrame:
    """Rolling OLS of y on x. Returns a DataFrame indexed by window end,
    with columns slope, intercept, r_squared.
    """
    if window < 3:
        raise ValueError("window must be >= 3")
    x, y = align_series(x, y)
    if len(x) < window:
        raise ValueError(f"need at least {window} overlapping observations, got {len(x)}")

    rows = []
    for end in range(window, len(x) + 1):
        xs = x.iloc[end - window : end].to_numpy()
        ys = y.iloc[end - window : end].to_numpy()
        reg = scipy_stats.linregress(xs, ys)
        rows.append(
            {
                "slope": reg.slope,
                "intercept": reg.intercept,
                "r_squared": reg.rvalue**2,
            }
        )
    return pd.DataFrame(rows, index=x.index[window - 1 :])


def compute_residuals(x: pd.Series | list[float], y: pd.Series | list[float]) -> pd.Series:
    """Residuals (y - fitted) of the OLS regression of y on x."""
    x, y = align_series(x, y)
    reg = scipy_stats.linregress(x.to_numpy(), y.to_numpy())
    fitted = reg.slope * x + reg.intercept
    return (y - fitted).rename("residual")


def residual_analysis(residuals: pd.Series | list[float]) -> StatResult:
    """Diagnostic summary of a regression's residuals: are they centered on
    zero and free of obvious lag-1 autocorrelation (a proxy for whether the
    linear model's independence assumption is reasonable)?
    """
    residuals = pd.Series(residuals).dropna()
    n = len(residuals)
    if n < 3:
        raise ValueError("need at least 3 residuals for analysis")

    mean = float(residuals.mean())
    std = float(residuals.std())
    skew = float(residuals.skew())
    kurtosis = float(residuals.kurt())
    autocorr_lag1 = float(residuals.autocorr(lag=1)) if n > 3 else float("nan")

    warnings: list[str] = []
    if std > 0 and abs(mean) > 0.1 * std:
        warnings.append("residual mean is not close to zero relative to its spread")
    if not np.isnan(autocorr_lag1) and abs(autocorr_lag1) > 0.3:
        warnings.append(
            f"lag-1 autocorrelation is {autocorr_lag1:.2f}; residuals may not be independent"
        )

    return StatResult(
        result={"mean": mean, "std": std},
        interpretation=(
            f"residuals have mean {mean:.4f}, std {std:.4f}, lag-1 autocorrelation "
            f"{autocorr_lag1:.2f}. "
            + ("No major diagnostic issues." if not warnings else "See warnings.")
        ),
        statistics={
            "mean": mean,
            "std": std,
            "skew": skew,
            "kurtosis": kurtosis,
            "autocorr_lag1": autocorr_lag1,
            "n": n,
        },
        significance={},
        warnings=warnings,
        assumptions=[
            "residuals come from a single well-specified linear regression",
            "observations are time-ordered (for the autocorrelation check to be meaningful)",
        ],
    )
