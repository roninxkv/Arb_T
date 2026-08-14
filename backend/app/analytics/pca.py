"""PCA factor extraction and residualization for cross-sectional stat arb
(see PROJECT_SPEC.md 5.2/5.3, ROADMAP.md Phase 8). Pure functions over a
returns DataFrame — no DB/HTTP side effects (ARCHITECTURE.md 3).

This is a plain statistical factor model: components are extracted from
the raw (mean-centered, not variance-scaled) return covariance, so
component 1 typically loads on broad market-wide co-movement.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA as SKPCA


@dataclass(frozen=True)
class PCAResult:
    symbols: list[str]
    n_components: int
    explained_variance_ratio: list[float]
    cumulative_variance_ratio: list[float]
    loadings: dict[str, list[float]]  # symbol -> loading per component
    factor_returns: pd.DataFrame  # index = date, columns = PC1..PCn


def pca_factors(returns: pd.DataFrame, n_components: int | None = None) -> PCAResult:
    returns = returns.dropna(how="any")
    symbols = list(returns.columns)
    if len(symbols) < 2:
        raise ValueError("need at least 2 symbols to run PCA")
    if len(returns) < 10:
        raise ValueError("need at least 10 overlapping observations to run PCA")

    n_components = min(n_components or 5, len(symbols), len(returns))

    model = SKPCA(n_components=n_components)
    factors = model.fit_transform(returns.to_numpy())

    loadings = {
        symbol: [float(model.components_[k, i]) for k in range(n_components)]
        for i, symbol in enumerate(symbols)
    }
    factor_df = pd.DataFrame(
        factors, index=returns.index, columns=[f"PC{k + 1}" for k in range(n_components)]
    )
    explained = [float(v) for v in model.explained_variance_ratio_]

    return PCAResult(
        symbols=symbols,
        n_components=n_components,
        explained_variance_ratio=explained,
        cumulative_variance_ratio=list(np.cumsum(explained)),
        loadings=loadings,
        factor_returns=factor_df,
    )


def residualize(y: pd.Series, factors: pd.DataFrame) -> pd.Series:
    """Regresses `y` on the given factor time series (e.g. the top PCA
    factors) via OLS and returns the residuals — the idiosyncratic
    component left once systematic/factor risk is removed, often used as a
    mean-reversion signal in cross-sectional stat arb.
    """
    aligned = pd.concat([y.rename("y"), factors], axis=1, join="inner").dropna()
    if len(aligned) < factors.shape[1] + 2:
        raise ValueError("not enough overlapping observations to residualize against these factors")

    design = np.column_stack([np.ones(len(aligned)), aligned[factors.columns].to_numpy()])
    target = aligned["y"].to_numpy()
    coeffs, *_ = np.linalg.lstsq(design, target, rcond=None)
    fitted = design @ coeffs
    return pd.Series(target - fitted, index=aligned.index, name="residual")
