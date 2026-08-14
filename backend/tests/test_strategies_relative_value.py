from datetime import date

import pytest

from app.schemas.options import OptionContractRead
from app.strategies import relative_value as rv
from app.strategies.types import OptionLeg, StockLeg

EXP = date(2024, 2, 1)
FAR_EXP = date(2024, 4, 1)
TRADE_DATE = date(2024, 1, 1)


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
        days_to_expiry=30,
    )


CONTRACTS = [
    _contract(95, EXP, "put", 2.0),
    _contract(100, EXP, "put", 3.0),
    _contract(105, EXP, "put", 5.0),
    _contract(95, EXP, "call", 6.0),
    _contract(100, EXP, "call", 4.0),
    _contract(105, EXP, "call", 2.5),
    _contract(100, FAR_EXP, "call", 7.0, iv=0.32),
]


def test_delta_neutral_hedge_shorts_shares_against_long_call():
    legs = [OptionLeg("call", 100, EXP, "long", entry_price=4.0, entry_iv=0.3)]
    hedge = rv.delta_neutral_hedge(legs, spot=100, trade_date=TRADE_DATE)
    assert isinstance(hedge, StockLeg)
    assert hedge.direction == "short"
    assert hedge.quantity > 0


def test_delta_neutral_hedge_longs_shares_against_long_put():
    legs = [OptionLeg("put", 100, EXP, "long", entry_price=4.0, entry_iv=0.3)]
    hedge = rv.delta_neutral_hedge(legs, spot=100, trade_date=TRADE_DATE)
    assert hedge.direction == "long"


def test_delta_neutral_hedge_raises_when_already_flat():
    legs = [StockLeg(direction="long", entry_price=100.0, quantity=0)]
    with pytest.raises(ValueError):
        rv.delta_neutral_hedge(legs, spot=100, trade_date=TRADE_DATE)


def test_calendar_from_term_structure_backwardation_note():
    legs, note = rv.calendar_from_term_structure(CONTRACTS, EXP, FAR_EXP, 100, "call", term_slope=-0.02)
    assert len(legs) == 2
    assert "backwardation" in note


def test_calendar_from_term_structure_contango_note():
    legs, note = rv.calendar_from_term_structure(CONTRACTS, EXP, FAR_EXP, 100, "call", term_slope=0.02)
    assert "contango" in note


def test_risk_reversal_picks_otm_strikes_and_correct_directions():
    legs, note = rv.risk_reversal_from_skew(CONTRACTS, EXP, spot=100, skew_slope=0.15)
    call_leg = next(leg for leg in legs if leg.option_type == "call")
    put_leg = next(leg for leg in legs if leg.option_type == "put")
    assert call_leg.direction == "long" and call_leg.strike >= 100
    assert put_leg.direction == "short" and put_leg.strike <= 100
    assert "equity-like" in note


def test_risk_reversal_flat_skew_note():
    _, note = rv.risk_reversal_from_skew(CONTRACTS, EXP, spot=100, skew_slope=-0.05)
    assert "directional bet" in note


def test_pairs_options_overlay_long_call_outperform_long_put_underperform():
    result = rv.pairs_options_overlay(CONTRACTS, CONTRACTS, EXP, outperform_strike=105, underperform_strike=95)
    assert result["outperform"][0].option_type == "call"
    assert result["outperform"][0].direction == "long"
    assert result["underperform"][0].option_type == "put"
    assert result["underperform"][0].direction == "long"


def test_dispersion_overlay_aggregates_greeks_and_cost():
    index_contracts = [_contract(100, EXP, "call", 3.0), _contract(100, EXP, "put", 3.0)]
    a_contracts = [_contract(50, EXP, "call", 2.0), _contract(50, EXP, "put", 2.0)]
    b_contracts = [_contract(200, EXP, "call", 8.0), _contract(200, EXP, "put", 8.0)]

    result = rv.dispersion_overlay(
        index_contracts,
        EXP,
        100,
        index_spot=100,
        index_trade_date=TRADE_DATE,
        components={
            "A": (a_contracts, EXP, 50, 50, 0.5),
            "B": (b_contracts, EXP, 200, 200, 0.5),
        },
    )
    assert set(result.component_legs) == {"A", "B"}
    assert result.warnings == []
    # short index straddle (credit) + long component straddles (debit) -> net should reflect both
    assert result.net_cost != 0


def test_dispersion_overlay_warns_on_missing_component_contract():
    index_contracts = [_contract(100, EXP, "call", 3.0), _contract(100, EXP, "put", 3.0)]
    result = rv.dispersion_overlay(
        index_contracts,
        EXP,
        100,
        index_spot=100,
        index_trade_date=TRADE_DATE,
        components={"A": ([], EXP, 50, 50, 0.5)},
    )
    assert len(result.warnings) == 1
    assert "A" not in result.component_legs
