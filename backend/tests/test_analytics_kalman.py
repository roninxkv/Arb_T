import numpy as np
import pandas as pd
import pytest

from app.analytics.kalman import kalman_hedge_ratio
from app.analytics.regression import linear_regression

N = 300


def _random_walk_x(seed: int = 42) -> pd.Series:
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2023-01-01", periods=N, freq="B")
    return pd.Series(100 + np.cumsum(rng.normal(0, 1, N)), index=idx)


def test_kalman_converges_to_constant_true_beta():
    x = _random_walk_x()
    y = 2.0 * x + 5.0  # exact, no noise
    result = kalman_hedge_ratio(y, x, delta=0.01, observation_variance=1e-6)
    assert result.beta.iloc[-20:].mean() == pytest.approx(2.0, abs=0.15)


def test_kalman_tracks_time_varying_beta_better_than_static_ols():
    x = _random_walk_x()
    true_beta = np.linspace(1, 3, N)
    y = pd.Series(true_beta * x.to_numpy(), index=x.index)

    kalman_result = kalman_hedge_ratio(y, x, delta=0.01, observation_variance=1e-6)
    static = linear_regression(x, y)

    kalman_error = abs(kalman_result.beta.iloc[-1] - true_beta[-1])
    static_error = abs(static.result["slope"] - true_beta[-1])
    assert kalman_error < static_error
    assert kalman_error < 0.1


def test_kalman_result_shapes_and_zscore_relationship():
    x = _random_walk_x()
    y = 1.5 * x + 2.0
    result = kalman_hedge_ratio(y, x, delta=0.01, observation_variance=1e-6)
    assert len(result.alpha) == len(result.beta) == len(result.innovation) == N
    # zscore is innovation scaled by its own std, so it should be well-behaved (not exploding)
    assert result.zscore.abs().median() < 5


def test_kalman_first_step_is_not_a_pathological_outlier():
    # a zero-initialized state covariance would make the filter treat
    # theta=[0,0] as a certain prior, producing a huge first-step
    # innovation before it's seen any data — the prior must be uninformative
    # enough that early z-scores stay in a sane range.
    x = _random_walk_x()
    y = 2.0 * x + 5.0
    result = kalman_hedge_ratio(y, x, delta=0.01, observation_variance=1e-6)
    assert result.zscore.abs().max() < 10


def test_kalman_rejects_invalid_delta():
    x = _random_walk_x()
    y = 2 * x
    with pytest.raises(ValueError):
        kalman_hedge_ratio(y, x, delta=0.0)
    with pytest.raises(ValueError):
        kalman_hedge_ratio(y, x, delta=1.0)


def test_kalman_rejects_non_positive_observation_variance():
    x = _random_walk_x()
    y = 2 * x
    with pytest.raises(ValueError):
        kalman_hedge_ratio(y, x, observation_variance=0.0)


def test_kalman_rejects_too_few_observations():
    x = pd.Series([1.0, 2.0, 3.0])
    y = pd.Series([2.0, 4.0, 6.0])
    with pytest.raises(ValueError):
        kalman_hedge_ratio(y, x)


def test_kalman_is_deterministic():
    x = _random_walk_x()
    y = 2.0 * x + 1.0
    r1 = kalman_hedge_ratio(y, x)
    r2 = kalman_hedge_ratio(y, x)
    assert r1.beta.equals(r2.beta)
