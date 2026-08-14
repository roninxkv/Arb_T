from datetime import date

import pytest

from app.providers.mock_provider import MockProvider
from app.services import stat_arb_lab_service as svc

START = date(2024, 1, 1)
END = date(2024, 12, 31)


def test_run_pca_shape_and_bounds():
    provider = MockProvider()
    result = svc.run_pca(provider, ["AAPL", "MSFT", "GOOGL", "SPY", "QQQ"], START, END)
    assert result.symbols == sorted(result.symbols)
    assert result.n_components <= 5
    assert len(result.explained_variance_ratio) == result.n_components
    assert sum(result.explained_variance_ratio) <= 1.0 + 1e-6
    assert result.cumulative_variance_ratio == sorted(result.cumulative_variance_ratio)
    assert len(result.factor_returns) > 0
    assert set(result.loadings.keys()) == set(result.symbols)


def test_run_pca_deterministic():
    provider = MockProvider()
    a = svc.run_pca(provider, ["AAPL", "MSFT", "GOOGL"], START, END)
    b = svc.run_pca(provider, ["AAPL", "MSFT", "GOOGL"], START, END)
    assert a.explained_variance_ratio == b.explained_variance_ratio


def test_run_pca_requires_two_symbols():
    provider = MockProvider()
    with pytest.raises(ValueError):
        svc.run_pca(provider, ["AAPL"], START, END)


def test_run_kalman_hedge_shape_and_bounds():
    provider = MockProvider()
    result = svc.run_kalman_hedge(provider, "KO", "PEP", START, END)
    assert result.symbol_a == "KO"
    assert result.symbol_b == "PEP"
    assert len(result.points) > 0
    assert result.current_beta == pytest.approx(result.points[-1].beta)
    assert result.current_zscore == pytest.approx(result.points[-1].zscore)


def test_run_kalman_hedge_raises_on_unknown_symbol_data_gap():
    provider = MockProvider()
    with pytest.raises(ValueError):
        svc.run_kalman_hedge(provider, "AAPL", "MSFT", date(2024, 1, 1), date(2024, 1, 2))


def test_run_basket_hedge_fits_and_tests_spread_stationarity():
    provider = MockProvider()
    result = svc.run_basket_hedge(provider, "AAPL", ["MSFT", "GOOGL", "SPY"], START, END)
    assert result.target_symbol == "AAPL"
    assert set(result.basket_symbols) == {"MSFT", "GOOGL", "SPY"}
    assert "hedge_ratios" in result.fit.result
    assert len(result.spread) > 0
    assert result.spread_stationarity is not None


def test_run_basket_hedge_requires_target_data():
    provider = MockProvider()
    with pytest.raises(ValueError):
        svc.run_basket_hedge(provider, "AAPL", ["MSFT"], date(2024, 1, 1), date(2024, 1, 1))


def test_vol_relative_value_scan_ranks_ascending_by_iv_minus_rv():
    provider = MockProvider()
    result = svc.vol_relative_value_scan(provider, ["AAPL", "MSFT", "GOOGL", "SPY", "QQQ"], as_of=date(2024, 6, 3))
    spreads = [r.iv_minus_rv for r in result.results]
    assert spreads == sorted(spreads)
    assert len(result.results) == 5


def test_vol_relative_value_scan_requires_two_symbols():
    provider = MockProvider()
    with pytest.raises(ValueError):
        svc.vol_relative_value_scan(provider, ["AAPL"])
