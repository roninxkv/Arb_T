from datetime import date

import pytest

from app.strategies.analysis import analyze_strategy, net_cost, nearest_expiration
from app.strategies.types import OptionLeg, StockLeg

TRADE_DATE = date(2024, 1, 1)
EXP = date(2024, 2, 1)


def test_long_call_unbounded_profit_bounded_loss():
    legs = [OptionLeg("call", 100, EXP, "long", entry_price=5.0, entry_iv=0.3)]
    r = analyze_strategy(legs, spot=100, trade_date=TRADE_DATE)
    assert r.max_profit is None
    assert r.max_loss == pytest.approx(-500.0)
    assert r.breakevens == pytest.approx([105.0])
    assert r.net_cost == pytest.approx(500.0)


def test_short_call_unbounded_loss_bounded_profit():
    legs = [OptionLeg("call", 100, EXP, "short", entry_price=5.0, entry_iv=0.3)]
    r = analyze_strategy(legs, spot=100, trade_date=TRADE_DATE)
    assert r.max_profit == pytest.approx(500.0)
    assert r.max_loss is None
    assert r.breakevens == pytest.approx([105.0])
    assert any("unbounded" in w for w in r.warnings)


def test_bull_call_vertical_spread():
    legs = [
        OptionLeg("call", 100, EXP, "long", entry_price=5.0, entry_iv=0.3),
        OptionLeg("call", 110, EXP, "short", entry_price=2.0, entry_iv=0.28),
    ]
    r = analyze_strategy(legs, spot=100, trade_date=TRADE_DATE)
    assert r.max_profit == pytest.approx(700.0, abs=0.01)
    assert r.max_loss == pytest.approx(-300.0)
    assert r.breakevens == pytest.approx([103.0])
    assert r.net_cost == pytest.approx(300.0)


def test_iron_condor():
    legs = [
        OptionLeg("put", 85, EXP, "long", entry_price=0.8, entry_iv=0.35),
        OptionLeg("put", 90, EXP, "short", entry_price=1.5, entry_iv=0.32),
        OptionLeg("call", 110, EXP, "short", entry_price=1.8, entry_iv=0.28),
        OptionLeg("call", 115, EXP, "long", entry_price=1.0, entry_iv=0.26),
    ]
    r = analyze_strategy(legs, spot=100, trade_date=TRADE_DATE)
    assert r.max_profit == pytest.approx(150.0)
    assert r.max_loss == pytest.approx(-350.0, abs=0.01)
    assert sorted(r.breakevens) == pytest.approx([88.5, 111.5])
    assert r.net_cost == pytest.approx(-150.0)  # net credit


def test_straddle_unbounded_profit_bounded_loss():
    legs = [
        OptionLeg("call", 100, EXP, "long", entry_price=4.0, entry_iv=0.3),
        OptionLeg("put", 100, EXP, "long", entry_price=3.8, entry_iv=0.3),
    ]
    r = analyze_strategy(legs, spot=100, trade_date=TRADE_DATE)
    assert r.max_profit is None
    assert r.max_loss == pytest.approx(-780.0)
    assert sorted(r.breakevens) == pytest.approx([92.2, 107.8])


def test_covered_call():
    legs = [
        StockLeg(direction="long", entry_price=100.0, quantity=100),
        OptionLeg("call", 105, EXP, "short", entry_price=3.0, entry_iv=0.25),
    ]
    r = analyze_strategy(legs, spot=100, trade_date=TRADE_DATE)
    assert r.max_profit == pytest.approx(800.0, abs=0.01)
    assert r.max_loss == pytest.approx(-9700.0)
    assert r.breakevens == pytest.approx([97.0])
    assert r.net_cost == pytest.approx(9700.0)


def test_net_cost_matches_debit_and_credit_conventions():
    debit = [OptionLeg("call", 100, EXP, "long", entry_price=5.0, entry_iv=0.3)]
    credit = [OptionLeg("call", 100, EXP, "short", entry_price=5.0, entry_iv=0.3)]
    assert net_cost(debit) == pytest.approx(500.0)
    assert net_cost(credit) == pytest.approx(-500.0)


def test_nearest_expiration_ignores_stock_legs():
    later = date(2024, 3, 1)
    legs = [
        StockLeg(direction="long", entry_price=100.0),
        OptionLeg("call", 100, EXP, "long", entry_price=5.0, entry_iv=0.3),
        OptionLeg("call", 105, later, "long", entry_price=4.0, entry_iv=0.3),
    ]
    assert nearest_expiration(legs) == EXP


def test_calendar_spread_uses_nearest_expiration_and_reprices_far_leg():
    near = date(2024, 2, 1)
    far = date(2024, 4, 1)
    legs = [
        OptionLeg("call", 100, near, "short", entry_price=3.0, entry_iv=0.30),
        OptionLeg("call", 100, far, "long", entry_price=6.0, entry_iv=0.30),
    ]
    r = analyze_strategy(legs, spot=100, trade_date=TRADE_DATE)
    assert r.expiration_view == near
    # at the near expiration, ATM, the far leg still has extrinsic value —
    # so the strategy shouldn't show a max loss anywhere near -net_cost*2
    assert r.net_cost == pytest.approx(300.0)
    assert all(abs(p.pnl) < 1000 for p in r.payoff_at_expiration)


def test_analyze_strategy_raises_on_empty_legs():
    with pytest.raises(ValueError):
        analyze_strategy([], spot=100, trade_date=TRADE_DATE)


def test_live_leg_without_entry_iv_raises():
    legs = [OptionLeg("call", 100, date(2024, 6, 1), "long", entry_price=5.0, entry_iv=None)]
    with pytest.raises(ValueError):
        analyze_strategy(legs, spot=100, trade_date=TRADE_DATE)


def test_greeks_delta_positive_for_long_call_negative_for_long_put():
    call_legs = [OptionLeg("call", 100, EXP, "long", entry_price=5.0, entry_iv=0.3)]
    put_legs = [OptionLeg("put", 100, EXP, "long", entry_price=5.0, entry_iv=0.3)]
    call_r = analyze_strategy(call_legs, spot=100, trade_date=TRADE_DATE)
    put_r = analyze_strategy(put_legs, spot=100, trade_date=TRADE_DATE)
    assert call_r.greeks.delta > 0
    assert put_r.greeks.delta < 0


def test_stock_leg_contributes_pure_delta():
    legs = [StockLeg(direction="long", entry_price=100.0, quantity=100)]
    r = analyze_strategy(legs, spot=100, trade_date=TRADE_DATE, expiration_view=date(2024, 2, 1))
    assert r.greeks.delta == pytest.approx(100.0)
    assert r.greeks.gamma == pytest.approx(0.0)
