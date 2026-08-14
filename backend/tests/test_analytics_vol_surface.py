import pytest

from app.analytics.vol_surface import (
    dispersion_analysis,
    iv_percentile,
    iv_rank,
    iv_vs_rv,
    skew_slope,
    term_structure_slope,
    volatility_regime,
)

HIST_IV = [0.1, 0.2, 0.3, 0.4, 0.5]


def test_iv_percentile():
    assert iv_percentile(0.3, HIST_IV) == pytest.approx(60.0)
    assert iv_percentile(0.1, HIST_IV) == pytest.approx(20.0)


def test_iv_percentile_raises_on_empty_history():
    with pytest.raises(ValueError):
        iv_percentile(0.3, [])


def test_iv_rank():
    assert iv_rank(0.3, HIST_IV) == pytest.approx(50.0)
    assert iv_rank(0.1, HIST_IV) == pytest.approx(0.0)
    assert iv_rank(0.5, HIST_IV) == pytest.approx(100.0)


def test_iv_rank_raises_on_zero_range():
    with pytest.raises(ValueError):
        iv_rank(0.2, [0.2, 0.2, 0.2])


def test_iv_vs_rv():
    result = iv_vs_rv(current_iv=0.25, realized_vol=0.20)
    assert result["spread"] == pytest.approx(0.05)
    assert result["ratio"] == pytest.approx(1.25)


def test_iv_vs_rv_raises_on_non_positive_rv():
    with pytest.raises(ValueError):
        iv_vs_rv(0.25, 0.0)


def test_term_structure_contango():
    years = [0.1, 0.25, 0.5, 1.0]
    iv = [0.20, 0.22, 0.24, 0.28]
    result = term_structure_slope(years, iv)
    assert result.result["slope"] > 0
    assert "upward-sloping" in result.interpretation


def test_term_structure_backwardation():
    years = [0.1, 0.25, 0.5, 1.0]
    iv = [0.35, 0.28, 0.22, 0.18]
    result = term_structure_slope(years, iv)
    assert result.result["slope"] < 0
    assert "backwardation" in result.interpretation


def test_skew_slope_negative_equity_like():
    # log_moneyness here follows app.analytics.options.moneyness's convention,
    # ln(spot/strike): positive x = strike below spot (downside/puts).
    # Equity-like skew has IV rising with x (downside richer) -> positive slope.
    log_moneyness = [-0.2, -0.1, 0.0, 0.1, 0.2]
    iv = [0.19, 0.20, 0.22, 0.26, 0.30]
    result = skew_slope(log_moneyness, iv)
    assert result.result["slope"] > 0
    assert "negative" in result.interpretation


def test_skew_slope_positive():
    log_moneyness = [-0.2, -0.1, 0.0, 0.1, 0.2]
    iv = [0.30, 0.26, 0.22, 0.20, 0.19]
    result = skew_slope(log_moneyness, iv)
    assert result.result["slope"] < 0
    assert "positive" in result.interpretation


@pytest.mark.parametrize(
    "current,expected_regime",
    [(1, "low"), (10, "normal"), (16, "elevated"), (20, "high")],
)
def test_volatility_regime_thresholds(current, expected_regime):
    hist = list(range(1, 21))
    result = volatility_regime(current, hist)
    assert result.result == expected_regime


def test_volatility_regime_raises_on_short_history():
    with pytest.raises(ValueError):
        volatility_regime(0.2, [0.1, 0.2, 0.3])


def test_dispersion_analysis_low_correlation():
    result = dispersion_analysis(
        index_iv=0.15, component_ivs={"A": 0.25, "B": 0.25}, weights={"A": 0.5, "B": 0.5}
    )
    assert result.result == pytest.approx(0.36, abs=1e-6)
    assert "Low implied correlation" in result.interpretation
    assert result.warnings == []


def test_dispersion_analysis_high_correlation_not_flagged_low():
    result = dispersion_analysis(
        index_iv=0.24, component_ivs={"A": 0.25, "B": 0.25}, weights={"A": 0.5, "B": 0.5}
    )
    assert "not obviously low" in result.interpretation


def test_dispersion_analysis_clips_and_warns_when_out_of_range():
    result = dispersion_analysis(
        index_iv=0.5, component_ivs={"A": 0.25, "B": 0.25}, weights={"A": 0.5, "B": 0.5}
    )
    assert result.result == pytest.approx(1.0)
    assert result.warnings


def test_dispersion_analysis_normalizes_weights():
    a = dispersion_analysis(0.15, {"A": 0.25, "B": 0.30}, {"A": 0.5, "B": 0.5})
    b = dispersion_analysis(0.15, {"A": 0.25, "B": 0.30}, {"A": 2, "B": 2})
    assert a.result == pytest.approx(b.result)


def test_dispersion_analysis_rejects_mismatched_keys():
    with pytest.raises(ValueError):
        dispersion_analysis(0.15, {"A": 0.25}, {"B": 1.0})


def test_dispersion_analysis_rejects_empty():
    with pytest.raises(ValueError):
        dispersion_analysis(0.15, {}, {})
