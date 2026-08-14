from datetime import date

import pytest

from app.providers.mock_provider import MockProvider
from app.services import volatility_service as vs

AS_OF = date(2024, 6, 3)


def test_term_structure_returns_fit_and_points():
    provider = MockProvider()
    resp = vs.term_structure(provider, "AAPL", as_of=AS_OF)
    assert resp.symbol == "AAPL"
    assert len(resp.points) >= 2
    assert "slope" in resp.fit.result
    assert resp.points == sorted(resp.points, key=lambda p: p.x)


def test_skew_returns_fit_and_points_for_given_expiration():
    provider = MockProvider()
    chain = provider.get_option_chain("AAPL", as_of=AS_OF)
    expiration = sorted({c.expiration for c in chain})[0]
    resp = vs.skew(provider, "AAPL", expiration=expiration, as_of=AS_OF)
    assert resp.expiration == expiration
    assert len(resp.points) >= 3
    # downside (x>0, strike below spot) should show richer IV than upside
    by_x = sorted(resp.points, key=lambda p: p.x)
    assert by_x[-1].y > by_x[0].y  # highest x (deepest downside) has higher IV than lowest x


def test_summary_returns_iv_rv_percentile_rank_and_regime():
    provider = MockProvider()
    resp = vs.summary(provider, "AAPL", as_of=AS_OF)
    assert resp.current_iv > 0
    assert resp.current_rv > 0
    assert resp.iv_vs_rv["spread"] == pytest.approx(resp.current_iv - resp.current_rv)
    assert 0.0 <= resp.iv_percentile <= 100.0
    assert resp.regime is not None
    assert resp.regime.result in ("low", "normal", "elevated", "high")


def test_summary_is_deterministic():
    provider = MockProvider()
    a = vs.summary(provider, "AAPL", as_of=AS_OF)
    b = vs.summary(provider, "AAPL", as_of=AS_OF)
    assert a == b


def test_dispersion_defaults_equal_weights_when_not_given():
    provider = MockProvider()
    resp = vs.dispersion(provider, "SPY", ["AAPL", "MSFT", "GOOGL"], as_of=AS_OF)
    assert resp.weights == {"AAPL": 1.0, "MSFT": 1.0, "GOOGL": 1.0}
    assert 0.0 <= resp.fit.result <= 1.0


def test_dispersion_rejects_mismatched_weights():
    provider = MockProvider()
    with pytest.raises(ValueError):
        vs.dispersion(provider, "SPY", ["AAPL", "MSFT"], weights={"AAPL": 1.0})
