"""Data structures for the derivative strategy builder. Plain dataclasses —
no DB/HTTP side effects (see ARCHITECTURE.md 3).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Literal, Union

Direction = Literal["long", "short"]
OptionType = Literal["call", "put"]

StrategyType = Literal[
    "directional_speculation",
    "volatility_speculation",
    "relative_value",
    "hedging",
    "statistical_arbitrage",
]


@dataclass(frozen=True)
class OptionLeg:
    option_type: OptionType
    strike: float
    expiration: date
    direction: Direction
    entry_price: float  # premium per share (mid, by convention across this codebase)
    quantity: int = 1  # contracts; each contract = 100 shares
    entry_iv: float | None = None  # needed to reprice this leg before its own expiration


@dataclass(frozen=True)
class StockLeg:
    direction: Direction
    entry_price: float  # price per share
    quantity: int = 100  # shares


Leg = Union[OptionLeg, StockLeg]


@dataclass(frozen=True)
class PortfolioGreeks:
    delta: float
    gamma: float
    theta: float
    vega: float
    rho: float


@dataclass(frozen=True)
class PayoffPoint:
    spot: float
    pnl: float


@dataclass(frozen=True)
class StrategyAnalysis:
    net_cost: float  # positive = debit paid, negative = credit received
    max_profit: float | None  # None = unbounded
    max_loss: float | None  # None = unbounded
    breakevens: list[float]
    greeks: PortfolioGreeks
    payoff_at_expiration: list[PayoffPoint]
    expiration_view: date
    strategy_type: StrategyType | None = None
    warnings: list[str] = field(default_factory=list)
    assumptions: list[str] = field(
        default_factory=lambda: [
            "all legs are assumed fillable at their quoted mid price",
            "max profit/loss and breakevens are found by scanning a wide but finite spot "
            "range (up to ~3x the highest relevant strike/price) plus each strike as a "
            "kink point; a move beyond that range is not modeled precisely",
            "legs still alive at the payoff view date are repriced via Black-Scholes "
            "holding each leg's entry implied volatility constant (no vol-surface drift)",
        ]
    )
