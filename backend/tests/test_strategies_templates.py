from datetime import date

import pytest

from app.schemas.options import OptionContractRead
from app.strategies import templates as t

EXP = date(2024, 2, 1)
FAR_EXP = date(2024, 4, 1)


def _contract(strike, expiration, option_type, mid, iv=0.3) -> OptionContractRead:
    return OptionContractRead(
        symbol="TEST",
        expiration=expiration,
        strike=strike,
        option_type=option_type,
        bid=mid - 0.05,
        ask=mid + 0.05,
        mid=mid,
        last=mid,
        volume=100,
        open_interest=500,
        implied_volatility=iv,
        delta=0.5,
        gamma=0.01,
        theta=-0.02,
        vega=0.1,
        rho=0.05,
        moneyness=0.0,
        intrinsic_value=0.0,
        extrinsic_value=mid,
        breakeven=strike + mid,
        days_to_expiry=(expiration - date(2024, 1, 1)).days,
    )


CONTRACTS = [
    _contract(90, EXP, "put", 1.0),
    _contract(95, EXP, "put", 1.8),
    _contract(100, EXP, "put", 3.0),
    _contract(100, EXP, "call", 5.0),
    _contract(105, EXP, "call", 2.5),
    _contract(110, EXP, "call", 1.2),
    _contract(115, EXP, "call", 0.6),
    _contract(100, FAR_EXP, "call", 8.0, iv=0.32),
    _contract(105, FAR_EXP, "call", 6.0, iv=0.31),
]


def test_vertical_spread_legs_and_directions():
    legs = t.vertical_spread(CONTRACTS, EXP, long_strike=100, short_strike=105, option_type="call")
    assert len(legs) == 2
    assert legs[0].direction == "long" and legs[0].strike == 100 and legs[0].entry_price == 5.0
    assert legs[1].direction == "short" and legs[1].strike == 105 and legs[1].entry_price == 2.5


def test_vertical_spread_rejects_equal_strikes():
    with pytest.raises(ValueError):
        t.vertical_spread(CONTRACTS, EXP, long_strike=100, short_strike=100, option_type="call")


def test_straddle_pulls_call_and_put_at_same_strike():
    legs = t.straddle(CONTRACTS, EXP, strike=100)
    types = {leg.option_type for leg in legs}
    assert types == {"call", "put"}
    assert all(leg.direction == "long" for leg in legs)
    assert all(leg.strike == 100 for leg in legs)


def test_strangle_requires_call_above_put():
    with pytest.raises(ValueError):
        t.strangle(CONTRACTS, EXP, call_strike=95, put_strike=100)
    legs = t.strangle(CONTRACTS, EXP, call_strike=105, put_strike=95)
    assert len(legs) == 2


def test_butterfly_shorts_middle_strike_double_quantity():
    legs = t.butterfly(CONTRACTS, EXP, low_strike=100, mid_strike=105, high_strike=110, option_type="call")
    by_strike = {leg.strike: leg for leg in legs}
    assert by_strike[100].direction == "long" and by_strike[100].quantity == 1
    assert by_strike[105].direction == "short" and by_strike[105].quantity == 2
    assert by_strike[110].direction == "long" and by_strike[110].quantity == 1


def test_butterfly_rejects_unordered_strikes():
    with pytest.raises(ValueError):
        t.butterfly(CONTRACTS, EXP, low_strike=105, mid_strike=100, high_strike=110, option_type="call")


def test_iron_condor_four_legs_correct_directions():
    legs = t.iron_condor(
        CONTRACTS, EXP, put_long_strike=90, put_short_strike=95, call_short_strike=105, call_long_strike=110
    )
    by_key = {(leg.strike, leg.option_type): leg for leg in legs}
    assert by_key[(90, "put")].direction == "long"
    assert by_key[(95, "put")].direction == "short"
    assert by_key[(105, "call")].direction == "short"
    assert by_key[(110, "call")].direction == "long"


def test_collar_includes_stock_and_option_legs():
    legs = t.collar(CONTRACTS, EXP, stock_entry_price=100.0, put_strike=95, call_strike=105)
    assert len(legs) == 3
    stock_legs = [leg for leg in legs if not hasattr(leg, "option_type")]
    assert len(stock_legs) == 1 and stock_legs[0].direction == "long"
    put_leg = next(leg for leg in legs if getattr(leg, "option_type", None) == "put")
    call_leg = next(leg for leg in legs if getattr(leg, "option_type", None) == "call")
    assert put_leg.direction == "long"
    assert call_leg.direction == "short"


def test_collar_rejects_put_above_call():
    with pytest.raises(ValueError):
        t.collar(CONTRACTS, EXP, stock_entry_price=100.0, put_strike=105, call_strike=95)


def test_covered_call_legs():
    legs = t.covered_call(CONTRACTS, EXP, stock_entry_price=100.0, call_strike=105)
    assert len(legs) == 2
    call_leg = next(leg for leg in legs if getattr(leg, "option_type", None) == "call")
    assert call_leg.direction == "short"


def test_cash_secured_put_single_short_leg():
    legs = t.cash_secured_put(CONTRACTS, EXP, strike=95)
    assert len(legs) == 1
    assert legs[0].direction == "short"
    assert legs[0].option_type == "put"


def test_calendar_spread_long_sells_near_buys_far():
    legs = t.calendar_spread(CONTRACTS, EXP, FAR_EXP, strike=100, option_type="call")
    near_leg = next(leg for leg in legs if leg.expiration == EXP)
    far_leg = next(leg for leg in legs if leg.expiration == FAR_EXP)
    assert near_leg.direction == "short"
    assert far_leg.direction == "long"


def test_calendar_spread_short_direction_flips_legs():
    legs = t.calendar_spread(CONTRACTS, EXP, FAR_EXP, strike=100, option_type="call", direction="short")
    near_leg = next(leg for leg in legs if leg.expiration == EXP)
    far_leg = next(leg for leg in legs if leg.expiration == FAR_EXP)
    assert near_leg.direction == "long"
    assert far_leg.direction == "short"


def test_calendar_spread_rejects_bad_expiration_order():
    with pytest.raises(ValueError):
        t.calendar_spread(CONTRACTS, FAR_EXP, EXP, strike=100, option_type="call")


def test_diagonal_spread_different_strikes_across_expirations():
    legs = t.diagonal_spread(
        CONTRACTS, EXP, FAR_EXP, near_strike=105, far_strike=100, option_type="call"
    )
    near_leg = next(leg for leg in legs if leg.expiration == EXP)
    far_leg = next(leg for leg in legs if leg.expiration == FAR_EXP)
    assert near_leg.strike == 105 and near_leg.direction == "short"
    assert far_leg.strike == 100 and far_leg.direction == "long"


def test_missing_contract_raises():
    with pytest.raises(ValueError):
        t.vertical_spread(CONTRACTS, EXP, long_strike=100, short_strike=999, option_type="call")


def test_unsolvable_iv_raises():
    contracts_with_gap = CONTRACTS + [_contract(999, EXP, "call", 0.01, iv=None)]
    with pytest.raises(ValueError):
        t.vertical_spread(contracts_with_gap, EXP, long_strike=100, short_strike=999, option_type="call")
