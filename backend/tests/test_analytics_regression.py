import numpy as np
import pandas as pd
import pytest

from app.analytics.regression import (
    compute_residuals,
    linear_regression,
    residual_analysis,
    rolling_regression,
)


def test_linear_regression_recovers_exact_line():
    x = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0])
    y = 2 * x + 1
    result = linear_regression(x, y)
    assert result.result["slope"] == pytest.approx(2.0)
    assert result.result["intercept"] == pytest.approx(1.0)
    assert result.statistics["r_squared"] == pytest.approx(1.0)
    assert result.significance["is_significant"] is True
    assert "small sample size" in result.warnings[0]


def test_linear_regression_no_relationship_is_not_significant():
    rng = np.random.default_rng(7)
    x = pd.Series(rng.normal(size=200))
    y = pd.Series(rng.normal(size=200))  # independent of x
    result = linear_regression(x, y)
    assert result.significance["is_significant"] is False


def test_rolling_regression_constant_slope_for_linear_relationship():
    x = pd.Series(range(20), dtype=float)
    y = 3 * x - 2
    result = rolling_regression(x, y, window=5)
    assert len(result) == 20 - 5 + 1
    assert result["slope"].tolist() == pytest.approx([3.0] * len(result))
    assert result["r_squared"].tolist() == pytest.approx([1.0] * len(result))


def test_rolling_regression_rejects_window_below_minimum():
    with pytest.raises(ValueError):
        rolling_regression([1.0, 2.0, 3.0], [1.0, 2.0, 3.0], window=2)


def test_compute_residuals_near_zero_for_exact_linear_fit():
    x = pd.Series([1.0, 2.0, 3.0, 4.0])
    y = 5 * x + 2
    residuals = compute_residuals(x, y)
    assert residuals.tolist() == pytest.approx([0.0, 0.0, 0.0, 0.0], abs=1e-9)


def test_residual_analysis_flags_nonzero_mean():
    residuals = pd.Series([1.0, 1.1, 0.9, 1.05, 0.95, 1.2, 0.8, 1.1, 1.0, 0.9])
    result = residual_analysis(residuals)
    assert result.statistics["mean"] == pytest.approx(residuals.mean())
    assert any("mean" in w for w in result.warnings)


def test_residual_analysis_raises_on_too_few_points():
    with pytest.raises(ValueError):
        residual_analysis([1.0, 2.0])
