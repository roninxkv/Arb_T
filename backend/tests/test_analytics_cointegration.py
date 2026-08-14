import numpy as np
import pandas as pd
import pytest

from app.analytics.cointegration import adf_test, engle_granger_cointegration, half_life

N = 300


def _ar1_stationary_series(seed: int, phi: float = 0.5) -> pd.Series:
    rng = np.random.default_rng(seed)
    eps = rng.normal(0, 1, N)
    vals = np.zeros(N)
    for i in range(1, N):
        vals[i] = phi * vals[i - 1] + eps[i]
    return pd.Series(vals)


def _random_walk(rng: np.random.Generator, offset: float = 0.0) -> pd.Series:
    return pd.Series(np.cumsum(rng.normal(0, 1, N)) + offset)


def test_adf_test_detects_stationary_series():
    series = _ar1_stationary_series(seed=42)
    result = adf_test(series)
    assert result.result is True
    assert result.significance["p_value"] < 0.05


def test_adf_test_fails_to_reject_random_walk():
    rng = np.random.default_rng(42)
    series = _random_walk(rng)
    result = adf_test(series)
    assert result.result is False
    assert result.significance["p_value"] >= 0.05


def test_adf_test_raises_on_too_few_observations():
    with pytest.raises(ValueError):
        adf_test([1.0, 2.0, 3.0])


def test_engle_granger_detects_cointegrated_pair():
    rng = np.random.default_rng(42)
    x = _random_walk(rng, offset=100.0)
    noise = np.zeros(N)
    for i in range(1, N):
        noise[i] = 0.5 * noise[i - 1] + rng.normal(0, 1)
    y = 2 * x + noise

    result = engle_granger_cointegration(y, x)
    assert result.result is True
    assert result.significance["p_value"] < 0.05
    assert result.statistics["hedge_ratio"] == pytest.approx(2.0, abs=0.1)


def test_engle_granger_rejects_independent_random_walks():
    x = _random_walk(np.random.default_rng(42), offset=100.0)
    y = _random_walk(np.random.default_rng(43), offset=50.0)

    result = engle_granger_cointegration(y, x)
    assert result.result is False
    assert result.significance["p_value"] >= 0.05


def test_engle_granger_raises_on_short_sample():
    with pytest.raises(ValueError):
        engle_granger_cointegration([1.0] * 10, [1.0] * 10)


def test_half_life_positive_for_mean_reverting_series():
    series = _ar1_stationary_series(seed=42)
    result = half_life(series)
    assert result.statistics["lambda"] < 0
    assert result.result > 0


def test_half_life_none_for_non_mean_reverting_series():
    # seed chosen so the random walk's sample lambda comes out >= 0
    # (a pure random walk's true lambda is 0; the sign of any given finite
    # sample's OLS estimate is noise, so the fixture is picked deterministically)
    rng = np.random.default_rng(4)
    series = _random_walk(rng)
    result = half_life(series)
    assert result.result is None
    assert any("mean-reverting" in w for w in result.warnings)


def test_half_life_raises_on_too_few_observations():
    with pytest.raises(ValueError):
        half_life([1.0, 2.0, 3.0])
