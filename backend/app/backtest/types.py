"""Data structures for the pairs backtesting engine. Plain dataclasses —
no DB/HTTP side effects (see ARCHITECTURE.md 3).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class BacktestParams:
    window: int = 30
    entry_z: float = 2.0
    exit_z: float = 0.5
    stop_z: float = 4.0
    max_holding_period: int | None = None
    initial_capital: float = 100_000.0
    position_size_pct: float = 0.10
    transaction_cost_bps: float = 5.0
    slippage_bps: float = 5.0


@dataclass(frozen=True)
class Trade:
    entry_ts: datetime
    exit_ts: datetime
    direction: str  # "long_spread" | "short_spread"
    entry_zscore: float
    exit_zscore: float
    hedge_ratio: float
    shares_a: float
    shares_b: float
    entry_price_a: float
    entry_price_b: float
    exit_price_a: float
    exit_price_b: float
    pnl: float
    return_pct: float
    holding_period: int
    exit_reason: str  # "exit_threshold" | "stop" | "max_holding_period" | "end_of_data"


@dataclass(frozen=True)
class EquityPoint:
    ts: datetime
    equity: float
    drawdown: float


@dataclass(frozen=True)
class BacktestResult:
    params: BacktestParams
    trades: list[Trade]
    equity_curve: list[EquityPoint]
    metrics: dict[str, float]
    warnings: list[str] = field(default_factory=list)
    assumptions: list[str] = field(
        default_factory=lambda: [
            "hedge ratio and z-score are recomputed each bar from a trailing "
            "rolling window (no future data), then frozen at the ratio in "
            "effect on the entry bar for the life of each trade",
            "signals and executions both use the same bar's closing price "
            "(no intrabar/next-open modeling)",
            "position sizing is a fixed percentage of current equity on leg A, "
            "with leg B sized by the hedge ratio",
            "transaction costs and slippage are charged as a flat bps of "
            "notional traded on both entry and exit",
        ]
    )
