"""Pairs backtesting engine: configurable entry/exit rules, sizing, costs,
no look-ahead bias. Populated starting Phase 3 (see ARCHITECTURE.md 1).
"""

from app.backtest.engine import run_pairs_backtest
from app.backtest.types import BacktestParams, BacktestResult, EquityPoint, Trade

__all__ = ["run_pairs_backtest", "BacktestParams", "BacktestResult", "EquityPoint", "Trade"]
