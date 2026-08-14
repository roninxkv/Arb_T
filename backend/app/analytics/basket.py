"""Basket/cross-sectional hedge models: generalizes the single-instrument
hedge ratio in `app/analytics/spread.py` to a basket of several hedge
instruments via multiple linear regression (see ROADMAP.md Phase 8). Pure
functions — no DB/HTTP side effects (ARCHITECTURE.md 3).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from app.analytics.types import StatResult


def basket_hedge_ratios(y: pd.Series | list[float], basket: pd.DataFrame) -> StatResult:
    """OLS regression of y on every column of `basket` simultaneously:
    y = intercept + sum(hedge_ratio_i * basket_i) + residual.
    """
    y = y if isinstance(y, pd.Series) else pd.Series(y)
    aligned = pd.concat([y.rename("y"), basket], axis=1, join="inner").dropna()
    n_predictors = basket.shape[1]
    if n_predictors < 1:
        raise ValueError("basket must have at least one column")
    if len(aligned) < n_predictors + 2:
        raise ValueError(
            f"need at least {n_predictors + 2} overlapping observations for a "
            f"{n_predictors}-instrument basket"
        )

    design = np.column_stack([np.ones(len(aligned)), aligned[basket.columns].to_numpy()])
    target = aligned["y"].to_numpy()
    coeffs, _, _, _ = np.linalg.lstsq(design, target, rcond=None)
    fitted = design @ coeffs
    residuals = target - fitted

    ss_res = float(np.sum(residuals**2))
    ss_tot = float(np.sum((target - target.mean()) ** 2))
    r_squared = 1 - ss_res / ss_tot if ss_tot > 0 else 0.0

    intercept = float(coeffs[0])
    hedge_ratios = {col: float(coeffs[i + 1]) for i, col in enumerate(basket.columns)}

    warnings: list[str] = []
    if len(aligned) < 30:
        warnings.append(f"small sample size (n={len(aligned)}); estimates may be unstable")
    corr = aligned[basket.columns].corr().to_numpy()
    off_diag = corr[~np.eye(len(basket.columns), dtype=bool)]
    if len(off_diag) and np.abs(off_diag).max() > 0.9:
        warnings.append("basket members are highly collinear (|corr| > 0.9); hedge ratios may be unstable")

    terms = " + ".join(f"{v:.4f}*{k}" for k, v in hedge_ratios.items())
    return StatResult(
        result={"intercept": intercept, "hedge_ratios": hedge_ratios},
        interpretation=f"y ≈ {intercept:.4f} + {terms} (R²={r_squared:.3f}, n={len(aligned)}).",
        statistics={"r_squared": r_squared, "n": len(aligned)},
        significance={},
        warnings=warnings,
        assumptions=[
            "relationship between y and the basket is linear and stable over the sample",
            "basket members are not (too) collinear",
        ],
    )


def basket_spread(
    y: pd.Series | list[float],
    basket: pd.DataFrame,
    hedge_ratios: dict[str, float],
    intercept: float = 0.0,
) -> pd.Series:
    y = y if isinstance(y, pd.Series) else pd.Series(y)
    missing = set(hedge_ratios) - set(basket.columns)
    if missing:
        raise ValueError(f"hedge_ratios references columns not in basket: {sorted(missing)}")

    aligned = pd.concat([y.rename("y"), basket], axis=1, join="inner").dropna()
    hedge_component = sum(hedge_ratios[col] * aligned[col] for col in hedge_ratios)
    return (aligned["y"] - intercept - hedge_component).rename("spread")
