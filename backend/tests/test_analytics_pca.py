import numpy as np
import pandas as pd
import pytest

from app.analytics.pca import pca_factors, residualize


def _single_factor_returns(seed: int = 42, n: int = 300) -> tuple[pd.DataFrame, dict]:
    rng = np.random.default_rng(seed)
    market = rng.normal(0, 0.01, n)
    idx = pd.date_range("2023-01-01", periods=n, freq="B")
    loadings_true = {"A": 1.0, "B": 1.5, "C": 0.5, "D": -0.8}
    returns = pd.DataFrame(
        {s: loadings_true[s] * market + rng.normal(0, 0.001, n) for s in loadings_true}, index=idx
    )
    return returns, loadings_true


def test_pca_first_component_dominates_single_factor_data():
    returns, _ = _single_factor_returns()
    result = pca_factors(returns, n_components=3)
    assert result.explained_variance_ratio[0] > 0.95
    assert result.n_components == 3
    assert set(result.symbols) == {"A", "B", "C", "D"}


def test_pca_cumulative_variance_is_monotonic_and_bounded():
    returns, _ = _single_factor_returns()
    result = pca_factors(returns, n_components=4)
    cum = result.cumulative_variance_ratio
    assert cum == sorted(cum)
    assert cum[-1] <= 1.0 + 1e-9


def test_pca_factor_returns_shape():
    returns, _ = _single_factor_returns()
    result = pca_factors(returns, n_components=2)
    assert list(result.factor_returns.columns) == ["PC1", "PC2"]
    assert len(result.factor_returns) == len(returns)


def test_pca_rejects_too_few_symbols():
    idx = pd.date_range("2023-01-01", periods=50, freq="B")
    returns = pd.DataFrame({"A": np.random.default_rng(1).normal(size=50)}, index=idx)
    with pytest.raises(ValueError):
        pca_factors(returns)


def test_pca_rejects_too_few_observations():
    idx = pd.date_range("2023-01-01", periods=5, freq="B")
    returns = pd.DataFrame({"A": [0.01] * 5, "B": [0.02] * 5}, index=idx)
    with pytest.raises(ValueError):
        pca_factors(returns)


def test_pca_drops_rows_with_any_nan():
    returns, _ = _single_factor_returns(n=50)
    returns.iloc[0, 0] = np.nan
    result = pca_factors(returns, n_components=2)
    assert len(result.factor_returns) == 49


def test_residualize_recovers_small_residual_for_near_pure_factor_symbol():
    returns, _ = _single_factor_returns()
    result = pca_factors(returns, n_components=1)
    resid = residualize(returns["A"], result.factor_returns[["PC1"]])
    assert resid.std() < returns["A"].std()


def test_residualize_raises_on_insufficient_overlap():
    idx = pd.date_range("2023-01-01", periods=2, freq="B")
    y = pd.Series([0.01, 0.02], index=idx)
    factors = pd.DataFrame({"PC1": [0.01, 0.02]}, index=idx)
    with pytest.raises(ValueError):
        residualize(y, factors)
