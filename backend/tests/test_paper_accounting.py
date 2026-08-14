import pytest

from app.paper.accounting import PositionState, apply_fill, unrealized_pnl

FLAT = PositionState(quantity=0.0, avg_cost=0.0)


def test_open_long():
    result = apply_fill(FLAT, "buy", 10, 100.0)
    assert result.new_position == PositionState(10.0, 100.0)
    assert result.realized_pnl == pytest.approx(0.0)
    assert result.cash_delta == pytest.approx(-1000.0)


def test_add_to_long_blends_avg_cost():
    pos = PositionState(10.0, 100.0)
    result = apply_fill(pos, "buy", 10, 110.0)
    assert result.new_position == PositionState(20.0, 105.0)
    assert result.realized_pnl == pytest.approx(0.0)
    assert result.cash_delta == pytest.approx(-1100.0)


def test_partial_close_long_realizes_pnl_cost_basis_unchanged():
    pos = PositionState(20.0, 105.0)
    result = apply_fill(pos, "sell", 5, 120.0)
    assert result.new_position == PositionState(15.0, 105.0)
    assert result.realized_pnl == pytest.approx(75.0)
    assert result.cash_delta == pytest.approx(600.0)


def test_full_close_long_resets_avg_cost_to_zero():
    pos = PositionState(15.0, 105.0)
    result = apply_fill(pos, "sell", 15, 130.0)
    assert result.new_position == PositionState(0.0, 0.0)
    assert result.realized_pnl == pytest.approx(375.0)
    assert result.cash_delta == pytest.approx(1950.0)


def test_flip_long_to_short():
    pos = PositionState(10.0, 100.0)
    result = apply_fill(pos, "sell", 15, 90.0)
    assert result.new_position == PositionState(-5.0, 90.0)
    assert result.realized_pnl == pytest.approx(-100.0)  # closed 10 long @ (90-100)
    assert result.cash_delta == pytest.approx(1350.0)


def test_open_short():
    result = apply_fill(FLAT, "sell", 10, 100.0)
    assert result.new_position == PositionState(-10.0, 100.0)
    assert result.realized_pnl == pytest.approx(0.0)
    assert result.cash_delta == pytest.approx(1000.0)


def test_add_to_short_blends_avg_cost():
    pos = PositionState(-10.0, 100.0)
    result = apply_fill(pos, "sell", 10, 90.0)
    assert result.new_position == PositionState(-20.0, 95.0)
    assert result.realized_pnl == pytest.approx(0.0)
    assert result.cash_delta == pytest.approx(900.0)


def test_cover_short_fully_realizes_pnl():
    pos = PositionState(-20.0, 95.0)
    result = apply_fill(pos, "buy", 20, 80.0)
    assert result.new_position == PositionState(0.0, 0.0)
    assert result.realized_pnl == pytest.approx(300.0)  # (95-80)*20
    assert result.cash_delta == pytest.approx(-1600.0)


def test_flip_short_to_long():
    pos = PositionState(-10.0, 100.0)
    result = apply_fill(pos, "buy", 15, 90.0)
    assert result.new_position == PositionState(5.0, 90.0)
    assert result.realized_pnl == pytest.approx(100.0)  # (100-90)*10 covered
    assert result.cash_delta == pytest.approx(-1350.0)


def test_apply_fill_rejects_non_positive_quantity():
    with pytest.raises(ValueError):
        apply_fill(FLAT, "buy", 0, 100.0)
    with pytest.raises(ValueError):
        apply_fill(FLAT, "buy", -5, 100.0)


def test_apply_fill_rejects_non_positive_price():
    with pytest.raises(ValueError):
        apply_fill(FLAT, "buy", 10, 0.0)


def test_unrealized_pnl_long_and_short():
    long_pos = PositionState(10.0, 100.0)
    short_pos = PositionState(-10.0, 100.0)
    assert unrealized_pnl(long_pos, 110.0) == pytest.approx(100.0)
    assert unrealized_pnl(short_pos, 110.0) == pytest.approx(-100.0)
    assert unrealized_pnl(short_pos, 90.0) == pytest.approx(100.0)


def test_sequence_of_fills_conserves_cash_plus_position_value():
    # a closed round trip should realize exactly the P&L implied by entry/exit prices
    pos = FLAT
    total_cash = 0.0
    total_realized = 0.0
    for side, qty, price in [("buy", 10, 100.0), ("buy", 5, 102.0), ("sell", 8, 108.0), ("sell", 7, 95.0)]:
        result = apply_fill(pos, side, qty, price)
        pos = result.new_position
        total_cash += result.cash_delta
        total_realized += result.realized_pnl
    assert pos == PositionState(0.0, 0.0)
    # fully flat: cash change must equal total realized P&L (no position value left)
    assert total_cash == pytest.approx(total_realized)
