"""Stationarity, cointegration, and mean-reversion speed. Pure functions —
no DB/HTTP side effects (see ARCHITECTURE.md 3).

Per PROJECT_SPEC.md 5.2: correlation alone is never sufficient to call a
pair a valid stat-arb candidate — this module supplies the cointegration/
stationarity evidence that correlation.py cannot.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from statsmodels.tsa.stattools import adfuller, coint

from app.analytics._utils import align_series
from app.analytics.regression import linear_regression
from app.analytics.spread import static_hedge_ratio
from app.analytics.types import StatResult

ALPHA = 0.05


def adf_test(series: pd.Series | list[float]) -> StatResult:
    """Augmented Dickey-Fuller test. Null hypothesis: the series has a unit
    root (is non-stationary). A low p-value is evidence of stationarity.
    """
    series = pd.Series(series).dropna()
    if len(series) < 8:
        raise ValueError("need at least 8 observations for a meaningful ADF test")

    adf_stat, p_value, used_lag, n_obs, crit_values, *_ = adfuller(series.to_numpy())
    is_stationary = p_value < ALPHA

    warnings: list[str] = []
    if n_obs < 30:
        warnings.append(f"small effective sample (n={n_obs}); ADF power is low")

    return StatResult(
        result=bool(is_stationary),
        interpretation=(
            f"ADF statistic={adf_stat:.4f}, p={p_value:.4f}. "
            f"{'Reject' if is_stationary else 'Fail to reject'} the unit-root null "
            f"at the {ALPHA:.0%} level — series is "
            f"{'likely stationary' if is_stationary else 'likely non-stationary'}."
        ),
        statistics={
            "adf_statistic": float(adf_stat),
            "used_lag": int(used_lag),
            "n_obs": int(n_obs),
            "critical_value_1pct": float(crit_values["1%"]),
            "critical_value_5pct": float(crit_values["5%"]),
            "critical_value_10pct": float(crit_values["10%"]),
        },
        significance={"p_value": float(p_value), "alpha": ALPHA, "is_significant": bool(is_stationary)},
        warnings=warnings,
        assumptions=[
            "series is a single time-ordered univariate sequence",
            "no structural breaks in the underlying process",
        ],
    )


def engle_granger_cointegration(
    y: pd.Series | list[float], x: pd.Series | list[float]
) -> StatResult:
    """Engle-Granger two-step cointegration test: regress y on x, then test
    the residual spread for a unit root. Null hypothesis: no cointegration.
    """
    y, x = align_series(y, x)
    if len(y) < 20:
        raise ValueError("need at least 20 overlapping observations for cointegration testing")

    t_stat, p_value, crit_values = coint(y.to_numpy(), x.to_numpy())
    hedge_ratio = static_hedge_ratio(y, x)
    is_cointegrated = p_value < ALPHA

    warnings: list[str] = []
    if len(y) < 60:
        warnings.append(f"short sample (n={len(y)}); cointegration estimate may be unstable")

    return StatResult(
        result=bool(is_cointegrated),
        interpretation=(
            f"Engle-Granger t-stat={t_stat:.4f}, p={p_value:.4f}, hedge_ratio={hedge_ratio:.4f}. "
            f"{'Evidence of' if is_cointegrated else 'No significant evidence of'} "
            f"cointegration at the {ALPHA:.0%} level. Correlation alone would not "
            "have been sufficient evidence for a stat-arb pair."
        ),
        statistics={
            "t_statistic": float(t_stat),
            "hedge_ratio": float(hedge_ratio),
            "critical_value_1pct": float(crit_values[0]),
            "critical_value_5pct": float(crit_values[1]),
            "critical_value_10pct": float(crit_values[2]),
            "n": len(y),
        },
        significance={"p_value": float(p_value), "alpha": ALPHA, "is_significant": bool(is_cointegrated)},
        warnings=warnings,
        assumptions=[
            "y and x are each individually non-stationary (integrated of order 1)",
            "the cointegrating relationship is linear and stable over the sample",
        ],
    )


def half_life(spread: pd.Series | list[float]) -> StatResult:
    """Mean-reversion half-life of a spread via an Ornstein-Uhlenbeck fit:
    regress delta(spread_t) on spread_{t-1}; half_life = -ln(2) / slope.
    A negative slope implies mean reversion; a slope >= 0 implies the
    spread is not currently mean-reverting.
    """
    spread = pd.Series(spread).dropna()
    if len(spread) < 10:
        raise ValueError("need at least 10 observations to estimate half-life")

    lagged = spread.shift(1).dropna()
    delta = spread.diff().dropna()
    lagged, delta = lagged.align(delta, join="inner")

    reg = linear_regression(lagged, delta)
    lam = reg.result["slope"]
    mean_reverting = lam < 0

    warnings = list(reg.warnings)
    hl: float | None
    if mean_reverting:
        hl = float(-np.log(2) / lam)
    else:
        hl = None
        warnings.append("estimated lambda >= 0: spread does not appear mean-reverting")

    return StatResult(
        result=hl,
        interpretation=(
            f"lambda={lam:.4f}. "
            + (
                f"Spread mean-reverts with an estimated half-life of {hl:.1f} periods."
                if hl is not None
                else "Spread shows no evidence of mean reversion over this sample."
            )
        ),
        statistics={"lambda": float(lam), "n": len(lagged)},
        significance=reg.significance,
        warnings=warnings,
        assumptions=[
            "spread follows an Ornstein-Uhlenbeck-like mean-reverting process",
            "the mean-reversion speed is constant over the sample window",
        ],
    )
