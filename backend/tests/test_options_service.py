from datetime import date, timedelta

import pytest

from app.providers.mock_provider import MockProvider
from app.services.options_service import get_chain, get_spot_price

AS_OF = date(2024, 6, 3)


def test_get_spot_price_matches_last_bar_close():
    provider = MockProvider()
    spot = get_spot_price(provider, "AAPL", AS_OF)
    bars = provider.get_historical_bars("AAPL", AS_OF - timedelta(days=10), AS_OF)
    assert spot == pytest.approx(bars[-1].close)


def test_get_chain_shape_and_determinism():
    provider = MockProvider()
    resp_a = get_chain(provider, "AAPL", as_of=AS_OF)
    resp_b = get_chain(provider, "AAPL", as_of=AS_OF)
    assert resp_a == resp_b
    assert resp_a.symbol == "AAPL"
    assert len(resp_a.contracts) > 0
    assert resp_a.expirations == sorted(resp_a.expirations)


def test_get_chain_solves_iv_and_greeks_for_liquid_contracts():
    provider = MockProvider()
    resp = get_chain(provider, "AAPL", as_of=AS_OF)
    near_atm = min(resp.contracts, key=lambda c: abs(c.strike - resp.spot))
    assert near_atm.implied_volatility is not None
    assert near_atm.delta is not None
    assert -1.0 <= near_atm.delta <= 1.0
    assert near_atm.gamma is not None and near_atm.gamma > 0


def test_get_chain_calls_have_higher_delta_than_puts_at_same_strike():
    provider = MockProvider()
    resp = get_chain(provider, "AAPL", as_of=AS_OF)
    by_key = {(c.strike, c.expiration, c.option_type): c for c in resp.contracts}
    for (strike, expiration, otype), c in by_key.items():
        if otype != "call" or c.delta is None:
            continue
        put = by_key.get((strike, expiration, "put"))
        if put is None or put.delta is None:
            continue
        assert c.delta > put.delta


def test_get_chain_filters_to_single_expiration():
    provider = MockProvider()
    full = get_chain(provider, "AAPL", as_of=AS_OF)
    one_expiry = full.expirations[0]
    resp = get_chain(provider, "AAPL", as_of=AS_OF, expiration=one_expiry)
    assert resp.expirations == [one_expiry]
    assert all(c.expiration == one_expiry for c in resp.contracts)


def test_get_chain_warnings_match_unsolved_contract_count():
    provider = MockProvider()
    resp = get_chain(provider, "AAPL", as_of=AS_OF)
    unsolved = sum(1 for c in resp.contracts if c.implied_volatility is None)
    if unsolved:
        assert str(unsolved) in resp.warnings[0]
    else:
        assert resp.warnings == []
