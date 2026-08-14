import pytest

from app.analytics.risk import (
    concentration,
    gross_exposure,
    max_drawdown,
    net_exposure,
    neutrality_checks,
    parametric_var,
    portfolio_beta,
    portfolio_volatility,
)

MV = {"A": 100.0, "B": -50.0}


def test_gross_and_net_exposure():
    assert gross_exposure(MV) == pytest.approx(150.0)
    assert net_exposure(MV) == pytest.approx(50.0)


def test_concentration_weights_and_herfindahl():
    result = concentration(MV)
    assert result["max_weight"] == pytest.approx(2 / 3)
    assert result["herfindahl"] == pytest.approx((2 / 3) ** 2 + (1 / 3) ** 2)
    assert result["weights"]["A"] == pytest.approx(2 / 3)


def test_concentration_empty_book():
    result = concentration({})
    assert result == {"max_weight": 0.0, "herfindahl": 0.0, "weights": {}}


def test_portfolio_beta_dollar_weighted():
    beta = portfolio_beta(MV, {"A": 1.2, "B": 0.8})
    assert beta == pytest.approx((100 / 150) * 1.2 + (-50 / 150) * 0.8)


def test_portfolio_beta_raises_on_missing_symbol():
    with pytest.raises(ValueError):
        portfolio_beta(MV, {"A": 1.2})


def test_portfolio_beta_raises_on_zero_gross():
    with pytest.raises(ValueError):
        portfolio_beta({}, {})


def test_portfolio_volatility_uncorrelated_book():
    cov = {("A", "A"): 0.04, ("B", "B"): 0.09, ("A", "B"): 0.0, ("B", "A"): 0.0}
    vol = portfolio_volatility(MV, cov)
    expected = ((2 / 3) ** 2 * 0.04 + (1 / 3) ** 2 * 0.09) ** 0.5
    assert vol == pytest.approx(expected)


def test_portfolio_volatility_empty_book_is_zero():
    assert portfolio_volatility({}, {}) == pytest.approx(0.0)


def test_parametric_var_matches_normal_quantile():
    result = parametric_var(portfolio_value=100_000, annualized_vol=0.20, confidence=0.95, horizon_days=1)
    assert result.result == pytest.approx(2072.32, abs=0.5)
    assert result.significance["confidence"] == 0.95
    assert "parametric" in result.warnings[0]


def test_parametric_var_scales_with_sqrt_horizon():
    one_day = parametric_var(100_000, 0.20, 0.95, 1)
    four_day = parametric_var(100_000, 0.20, 0.95, 4)
    assert four_day.result == pytest.approx(one_day.result * 2, rel=1e-6)  # sqrt(4)=2


def test_parametric_var_rejects_invalid_confidence():
    with pytest.raises(ValueError):
        parametric_var(100_000, 0.2, confidence=1.5)


def test_max_drawdown():
    assert max_drawdown([100, 110, 90, 95, 120, 80]) == pytest.approx(-1 / 3)


def test_max_drawdown_monotonic_increase_is_zero():
    assert max_drawdown([100, 110, 120]) == pytest.approx(0.0)


def test_max_drawdown_raises_on_empty():
    with pytest.raises(ValueError):
        max_drawdown([])


def test_neutrality_checks_flags_violations():
    result = neutrality_checks(
        net_exp=50, gross_exp=150, beta=0.5333, sector_weights={"tech": 0.6, "energy": 0.4}
    )
    assert result["dollar_neutral"] is False
    assert result["beta_neutral"] is False
    assert result["sector_neutral"] is False
    assert result["max_sector_weight"] == pytest.approx(0.6)


def test_neutrality_checks_passes_when_within_thresholds():
    result = neutrality_checks(net_exp=2, gross_exp=150, beta=0.05, sector_weights={"tech": 0.3, "energy": 0.3})
    assert result["dollar_neutral"] is True
    assert result["beta_neutral"] is True
    assert result["sector_neutral"] is True
