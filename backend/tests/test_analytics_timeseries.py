import math

import numpy as np
import pandas as pd
import pytest

from app.analytics.timeseries import (
    ema,
    log_returns,
    moving_average,
    realized_volatility,
    rolling_std,
    simple_returns,
)


def test_simple_returns():
    prices = pd.Series([100.0, 110.0, 121.0])
    result = simple_returns(prices)
    assert result.tolist() == pytest.approx([0.10, 0.10])


def test_log_returns():
    prices = pd.Series([100.0, 100.0 * math.e])
    result = log_returns(prices)
    assert result.tolist() == pytest.approx([1.0])


def test_moving_average():
    series = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0])
    result = moving_average(series, window=3)
    assert result.tolist() == pytest.approx([2.0, 3.0, 4.0])


def test_moving_average_rejects_invalid_window():
    with pytest.raises(ValueError):
        moving_average([1.0, 2.0], window=0)


def test_ema_matches_hand_computed_values():
    # span=3 -> alpha = 2/(span+1) = 0.5
    series = pd.Series([1.0, 2.0, 3.0])
    result = ema(series, span=3)
    assert result.tolist() == pytest.approx([1.0, 1.5, 2.25])


def test_rolling_std_matches_pandas_ddof1():
    series = pd.Series([1.0, 2.0, 4.0, 8.0])
    result = rolling_std(series, window=2)
    expected = series.rolling(window=2).std().dropna().tolist()
    assert result.tolist() == pytest.approx(expected)


def test_realized_volatility_annualized_scales_by_sqrt_periods():
    prices = pd.Series(100 * np.exp(np.cumsum(np.full(30, 0.001))))
    non_annualized = realized_volatility(prices, window=5, annualize=False)
    annualized = realized_volatility(prices, window=5, annualize=True, periods_per_year=252)
    assert annualized.tolist() == pytest.approx((non_annualized * math.sqrt(252)).tolist())
