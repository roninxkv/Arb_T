import numpy as np
import pandas as pd
import pytest

from app.analytics.basket import basket_hedge_ratios, basket_spread

N = 200


def _basket_and_target(seed: int = 42):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2023-01-01", periods=N, freq="B")
    a = pd.Series(100 + np.cumsum(rng.normal(0, 1, N)), index=idx)
    b = pd.Series(50 + np.cumsum(rng.normal(0, 1, N)), index=idx)
    c = pd.Series(80 + np.cumsum(rng.normal(0, 1, N)), index=idx)
    basket = pd.DataFrame({"A": a, "B": b, "C": c})
    y = 2 * a + 3 * b - 1 * c + 10 + rng.normal(0, 0.1, N)
    return y, basket


def test_basket_hedge_ratios_recovers_true_coefficients():
    y, basket = _basket_and_target()
    result = basket_hedge_ratios(y, basket)
    assert result.result["intercept"] == pytest.approx(10.0, abs=0.2)
    assert result.result["hedge_ratios"]["A"] == pytest.approx(2.0, abs=0.05)
    assert result.result["hedge_ratios"]["B"] == pytest.approx(3.0, abs=0.05)
    assert result.result["hedge_ratios"]["C"] == pytest.approx(-1.0, abs=0.05)
    assert result.statistics["r_squared"] > 0.99


def test_basket_hedge_ratios_rejects_empty_basket():
    y = pd.Series([1.0, 2.0, 3.0])
    with pytest.raises(ValueError):
        basket_hedge_ratios(y, pd.DataFrame(index=[0, 1, 2]))


def test_basket_hedge_ratios_rejects_insufficient_observations():
    idx = pd.date_range("2023-01-01", periods=3, freq="B")
    y = pd.Series([1.0, 2.0, 3.0], index=idx)
    basket = pd.DataFrame({"A": [1.0, 2.0, 3.0], "B": [2.0, 3.0, 4.0]}, index=idx)
    with pytest.raises(ValueError):
        basket_hedge_ratios(y, basket)


def test_basket_hedge_ratios_warns_on_high_collinearity():
    idx = pd.date_range("2023-01-01", periods=50, freq="B")
    rng = np.random.default_rng(1)
    a = pd.Series(rng.normal(size=50).cumsum(), index=idx)
    b = a * 1.0001  # near-perfectly collinear with a
    y = pd.Series(2 * a.to_numpy() + rng.normal(0, 0.01, 50), index=idx)
    result = basket_hedge_ratios(y, pd.DataFrame({"A": a, "B": b}))
    assert any("collinear" in w for w in result.warnings)


def test_basket_spread_matches_residual_noise_level():
    y, basket = _basket_and_target()
    result = basket_hedge_ratios(y, basket)
    spread = basket_spread(y, basket, result.result["hedge_ratios"], result.result["intercept"])
    assert spread.std() == pytest.approx(0.1, abs=0.02)


def test_basket_spread_rejects_unknown_hedge_ratio_columns():
    y, basket = _basket_and_target()
    with pytest.raises(ValueError):
        basket_spread(y, basket, {"NOT_IN_BASKET": 1.0})
