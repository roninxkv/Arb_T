import pandas as pd
import pytest

from app.analytics.correlation import beta, correlation, covariance, rolling_correlation


def test_correlation_perfectly_positive():
    a = pd.Series([1.0, 2.0, 3.0, 4.0])
    b = pd.Series([2.0, 4.0, 6.0, 8.0])
    assert correlation(a, b) == pytest.approx(1.0)


def test_correlation_perfectly_negative():
    a = pd.Series([1.0, 2.0, 3.0, 4.0])
    b = pd.Series([8.0, 6.0, 4.0, 2.0])
    assert correlation(a, b) == pytest.approx(-1.0)


def test_correlation_aligns_on_index_and_drops_nan():
    a = pd.Series([1.0, 2.0, 3.0], index=[0, 1, 2])
    b = pd.Series([10.0, 20.0, None, 40.0], index=[0, 1, 2, 3])
    # only indices 0,1 overlap with non-NaN b -> still >= 2 obs required
    assert correlation(a, b) == pytest.approx(1.0)


def test_correlation_raises_on_insufficient_overlap():
    a = pd.Series([1.0], index=[0])
    b = pd.Series([1.0], index=[0])
    with pytest.raises(ValueError):
        correlation(a, b)


def test_rolling_correlation_length():
    a = pd.Series(range(10), dtype=float)
    b = pd.Series(range(10), dtype=float)
    result = rolling_correlation(a, b, window=3)
    assert len(result) == 10 - 3 + 1
    assert result.tolist() == pytest.approx([1.0] * len(result))


def test_covariance_sign_matches_relationship():
    a = pd.Series([1.0, 2.0, 3.0, 4.0])
    b = pd.Series([4.0, 3.0, 2.0, 1.0])
    assert covariance(a, b) < 0


def test_beta_recovers_exact_coefficient_when_noiseless():
    market = pd.Series([0.01, -0.02, 0.03, 0.015, -0.01])
    asset = 1.5 * market
    assert beta(asset, market) == pytest.approx(1.5)


def test_beta_raises_on_zero_variance_market():
    market = pd.Series([0.01, 0.01, 0.01])
    asset = pd.Series([0.02, 0.01, 0.03])
    with pytest.raises(ValueError):
        beta(asset, market)
