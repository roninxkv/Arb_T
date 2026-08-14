import math

import pytest

from app.analytics.options import (
    Greeks,
    bs_greeks,
    bs_price,
    breakeven,
    extrinsic_value,
    implied_volatility,
    intrinsic_value,
    moneyness,
)

S, K, T, R, VOL = 100.0, 100.0, 1.0, 0.05, 0.2


def test_put_call_parity():
    call = bs_price(S, K, T, R, VOL, "call")
    put = bs_price(S, K, T, R, VOL, "put")
    assert call - put == pytest.approx(S - K * math.exp(-R * T), abs=1e-8)


def test_deltas_differ_by_one():
    call_greeks = bs_greeks(S, K, T, R, VOL, "call")
    put_greeks = bs_greeks(S, K, T, R, VOL, "put")
    assert call_greeks.delta - put_greeks.delta == pytest.approx(1.0, abs=1e-8)


def test_gamma_and_vega_identical_for_call_and_put():
    call_greeks = bs_greeks(S, K, T, R, VOL, "call")
    put_greeks = bs_greeks(S, K, T, R, VOL, "put")
    assert call_greeks.gamma == pytest.approx(put_greeks.gamma, abs=1e-8)
    assert call_greeks.vega == pytest.approx(put_greeks.vega, abs=1e-8)


def test_deep_itm_call_delta_near_one_deep_otm_near_zero():
    deep_itm = bs_greeks(S, strike=10.0, time_to_expiry=T, rate=R, vol=VOL, option_type="call")
    deep_otm = bs_greeks(S, strike=1000.0, time_to_expiry=T, rate=R, vol=VOL, option_type="call")
    assert deep_itm.delta > 0.99
    assert deep_otm.delta < 0.01


@pytest.mark.parametrize("option_type", ["call", "put"])
def test_delta_matches_finite_difference_of_price(option_type):
    h = 0.01
    price_up = bs_price(S + h, K, T, R, VOL, option_type)
    price_down = bs_price(S - h, K, T, R, VOL, option_type)
    numeric_delta = (price_up - price_down) / (2 * h)
    analytic_delta = bs_greeks(S, K, T, R, VOL, option_type).delta
    assert numeric_delta == pytest.approx(analytic_delta, abs=1e-4)


@pytest.mark.parametrize("option_type", ["call", "put"])
def test_gamma_matches_finite_difference_of_delta(option_type):
    h = 0.01
    delta_up = bs_greeks(S + h, K, T, R, VOL, option_type).delta
    delta_down = bs_greeks(S - h, K, T, R, VOL, option_type).delta
    numeric_gamma = (delta_up - delta_down) / (2 * h)
    analytic_gamma = bs_greeks(S, K, T, R, VOL, option_type).gamma
    assert numeric_gamma == pytest.approx(analytic_gamma, abs=1e-3)


@pytest.mark.parametrize("option_type", ["call", "put"])
def test_vega_matches_finite_difference_of_price_wrt_vol(option_type):
    h = 0.0001
    price_up = bs_price(S, K, T, R, VOL + h, option_type)
    price_down = bs_price(S, K, T, R, VOL - h, option_type)
    numeric_vega_per_unit_vol = (price_up - price_down) / (2 * h)
    analytic_vega_per_point = bs_greeks(S, K, T, R, VOL, option_type).vega
    # analytic vega is scaled per 0.01 vol move (a "vol point")
    assert numeric_vega_per_unit_vol / 100 == pytest.approx(analytic_vega_per_point, abs=1e-4)


@pytest.mark.parametrize("option_type", ["call", "put"])
def test_theta_matches_finite_difference_of_price_wrt_time(option_type):
    h = 1e-4
    # theta is the cost of one day passing, i.e. -dPrice/dT scaled to a day
    price_now = bs_price(S, K, T, R, VOL, option_type)
    price_later = bs_price(S, K, T - h, R, VOL, option_type)
    numeric_theta_per_year = -(price_now - price_later) / h
    analytic_theta_per_day = bs_greeks(S, K, T, R, VOL, option_type).theta
    assert numeric_theta_per_year / 365 == pytest.approx(analytic_theta_per_day, abs=1e-2)


@pytest.mark.parametrize("option_type", ["call", "put"])
@pytest.mark.parametrize("true_vol", [0.10, 0.25, 0.60, 1.2])
def test_implied_volatility_round_trips_bs_price(option_type, true_vol):
    price = bs_price(S, K, T, R, true_vol, option_type)
    recovered = implied_volatility(price, S, K, T, R, option_type)
    assert recovered == pytest.approx(true_vol, abs=1e-4)


def test_implied_volatility_rejects_price_below_intrinsic():
    with pytest.raises(ValueError):
        implied_volatility(price=0.01, spot=200.0, strike=100.0, time_to_expiry=T, rate=R, option_type="call")


def test_moneyness_zero_at_the_money():
    assert moneyness(100.0, 100.0) == pytest.approx(0.0)
    assert moneyness(110.0, 100.0) > 0
    assert moneyness(90.0, 100.0) < 0


def test_intrinsic_and_extrinsic_value():
    assert intrinsic_value(110.0, 100.0, "call") == pytest.approx(10.0)
    assert intrinsic_value(90.0, 100.0, "call") == pytest.approx(0.0)
    assert intrinsic_value(90.0, 100.0, "put") == pytest.approx(10.0)
    assert extrinsic_value(price=12.0, spot=110.0, strike=100.0, option_type="call") == pytest.approx(2.0)


def test_breakeven():
    assert breakeven(strike=100.0, price=5.0, option_type="call") == pytest.approx(105.0)
    assert breakeven(strike=100.0, price=5.0, option_type="put") == pytest.approx(95.0)


def test_greeks_is_a_plain_dataclass():
    g = bs_greeks(S, K, T, R, VOL, "call")
    assert isinstance(g, Greeks)
    assert set(g.__dataclass_fields__) == {"delta", "gamma", "theta", "vega", "rho"}
