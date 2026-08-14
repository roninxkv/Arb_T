"""Paper-broker position accounting: average-cost basis, realized P&L, and
cash movement for a single fill against a single-symbol position. Pure
function over plain data — no DB/HTTP side effects (see ARCHITECTURE.md 3).
Critical accounting logic like this needs deterministic-fixture unit tests
per CLAUDE.md.

Handles opening, adding to, partially closing, fully closing, and flipping
(long -> short or short -> long) a position, in one code path.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

Side = Literal["buy", "sell"]


@dataclass(frozen=True)
class PositionState:
    quantity: float  # positive = long, negative = short, 0 = flat
    avg_cost: float  # cost basis per share of the current position; meaningless if flat


@dataclass(frozen=True)
class FillResult:
    new_position: PositionState
    realized_pnl: float
    cash_delta: float  # positive = cash received, negative = cash paid


def apply_fill(position: PositionState, side: Side, quantity: float, price: float) -> FillResult:
    if quantity <= 0:
        raise ValueError("quantity must be positive")
    if price <= 0:
        raise ValueError("price must be positive")

    signed_qty = quantity if side == "buy" else -quantity
    cash_delta = -signed_qty * price
    old_qty = position.quantity
    new_qty = old_qty + signed_qty

    same_direction_or_flat = old_qty == 0 or (old_qty > 0) == (signed_qty > 0)

    if same_direction_or_flat:
        total_cost = position.avg_cost * abs(old_qty) + price * abs(signed_qty)
        new_avg_cost = total_cost / abs(new_qty) if new_qty != 0 else 0.0
        realized_pnl = 0.0
    else:
        closing_qty = min(abs(signed_qty), abs(old_qty))
        if old_qty > 0:
            realized_pnl = (price - position.avg_cost) * closing_qty
        else:
            realized_pnl = (position.avg_cost - price) * closing_qty

        if abs(signed_qty) > abs(old_qty):
            new_avg_cost = price  # flipped through flat into the opposite side
        elif new_qty == 0:
            new_avg_cost = 0.0
        else:
            new_avg_cost = position.avg_cost  # still same direction, just reduced

    return FillResult(
        new_position=PositionState(quantity=new_qty, avg_cost=new_avg_cost),
        realized_pnl=realized_pnl,
        cash_delta=cash_delta,
    )


def unrealized_pnl(position: PositionState, current_price: float) -> float:
    return (current_price - position.avg_cost) * position.quantity
