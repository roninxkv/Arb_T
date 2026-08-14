"""Standard performance metrics for a backtest equity curve + trade log.
Pure function — no DB/HTTP side effects (see ARCHITECTURE.md 3).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from app.backtest.types import EquityPoint, Trade


def compute_metrics(
    equity_curve: list[EquityPoint], trades: list[Trade], periods_per_year: int = 252
) -> dict[str, float]:
    if not equity_curve:
        raise ValueError("equity_curve must be non-empty")

    equity = pd.Series([p.equity for p in equity_curve])
    drawdowns = pd.Series([p.drawdown for p in equity_curve])
    returns = equity.pct_change().dropna()

    n = len(equity)
    total_return = float(equity.iloc[-1] / equity.iloc[0] - 1)
    years = n / periods_per_year
    annualized_return = (
        float((1 + total_return) ** (1 / years) - 1) if years > 0 and 1 + total_return > 0 else float("nan")
    )
    annualized_vol = float(returns.std() * np.sqrt(periods_per_year)) if len(returns) > 1 else 0.0

    sharpe = (
        float(returns.mean() / returns.std() * np.sqrt(periods_per_year))
        if len(returns) > 1 and returns.std() > 0
        else 0.0
    )
    downside = returns[returns < 0]
    sortino = (
        float(returns.mean() / downside.std() * np.sqrt(periods_per_year))
        if len(downside) > 1 and downside.std() > 0
        else 0.0
    )

    max_drawdown = float(drawdowns.min())
    calmar = float(annualized_return / abs(max_drawdown)) if max_drawdown < 0 else 0.0

    pnls = [t.pnl for t in trades]
    wins = [p for p in pnls if p > 0]
    losses = [p for p in pnls if p < 0]
    win_rate = float(len(wins) / len(trades)) if trades else 0.0
    profit_factor = float(sum(wins) / abs(sum(losses))) if losses else float("inf") if wins else 0.0
    avg_trade_pnl = float(np.mean(pnls)) if pnls else 0.0
    median_trade_pnl = float(np.median(pnls)) if pnls else 0.0
    avg_holding_period = float(np.mean([t.holding_period for t in trades])) if trades else 0.0
    avg_entry_zscore = float(np.mean([abs(t.entry_zscore) for t in trades])) if trades else 0.0
    avg_exit_zscore = float(np.mean([abs(t.exit_zscore) for t in trades])) if trades else 0.0

    total_notional = sum(
        abs(t.shares_a) * t.entry_price_a + abs(t.shares_b) * t.entry_price_b for t in trades
    )
    turnover = float(total_notional / equity.mean()) if len(equity) and equity.mean() > 0 else 0.0
    exposure = float(sum(t.holding_period for t in trades) / n) if n > 0 else 0.0

    return {
        "total_return": total_return,
        "annualized_return": annualized_return,
        "annualized_volatility": annualized_vol,
        "sharpe": sharpe,
        "sortino": sortino,
        "max_drawdown": max_drawdown,
        "calmar": calmar,
        "win_rate": win_rate,
        "profit_factor": profit_factor,
        "avg_trade_pnl": avg_trade_pnl,
        "median_trade_pnl": median_trade_pnl,
        "turnover": turnover,
        "exposure": exposure,
        "trade_count": float(len(trades)),
        "avg_holding_period": avg_holding_period,
        "avg_entry_zscore": avg_entry_zscore,
        "avg_exit_zscore": avg_exit_zscore,
    }
