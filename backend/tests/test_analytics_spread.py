import numpy as np
import pandas as pd
import pytest

from app.analytics.spread import rolling_hedge_ratio, spread, static_hedge_ratio, zscore


def test_static_hedge_ratio_recovers_exact_ratio():
    x = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0])
    y = 2.0 * x
    assert static_hedge_ratio(y, x) == pytest.approx(2.0)


def test_rolling_hedge_ratio_shape_and_value():
    x = pd.Series(range(1, 21), dtype=float)
    y = 1.5 * x
    result = rolling_hedge_ratio(y, x, window=5)
    assert len(result) == 20 - 5 + 1
    assert result.tolist() == pytest.approx([1.5] * len(result))


def test_spread_with_scalar_hedge_ratio():
    y = pd.Series([10.0, 20.0, 30.0])
    x = pd.Series([1.0, 2.0, 3.0])
    result = spread(y, x, hedge_ratio=2.0)
    assert result.tolist() == pytest.approx([8.0, 16.0, 24.0])


def test_spread_with_series_hedge_ratio_drops_unavailable_rows():
    y = pd.Series([10.0, 20.0, 30.0])
    x = pd.Series([1.0, 2.0, 3.0])
    hr = pd.Series([np.nan, 2.0, 2.0])
    result = spread(y, x, hedge_ratio=hr)
    assert len(result) == 2
    assert result.tolist() == pytest.approx([16.0, 24.0])


def test_zscore_full_sample_has_zero_mean_unit_std():
    series = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0])
    result = zscore(series)
    assert result.mean() == pytest.approx(0.0, abs=1e-9)
    assert result.std() == pytest.approx(1.0)


def test_zscore_rolling_window_length():
    series = pd.Series(range(10), dtype=float)
    result = zscore(series, window=4)
    assert len(result) == 10 - 4 + 1


def test_zscore_raises_on_zero_variance():
    series = pd.Series([5.0, 5.0, 5.0])
    with pytest.raises(ValueError):
        zscore(series)
