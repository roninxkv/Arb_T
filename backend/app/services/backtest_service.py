"""Runs a pairs backtest through the pure `app/backtest` engine and
persists the result so the Backtests page can list past runs without
recomputing them (see ARCHITECTURE.md 3).
"""

from __future__ import annotations

from dataclasses import asdict
from datetime import date, timedelta

import pandas as pd
from sqlalchemy.orm import Session

from app.backtest.engine import run_pairs_backtest
from app.backtest.types import BacktestParams, EquityPoint, Trade
from app.models.backtest import Backtest
from app.providers.base import MarketDataProvider
from app.schemas.backtest import BacktestRunRequest


def _closes_by_ts(bars) -> pd.Series:
    return pd.Series({b.ts: b.close for b in bars}).sort_index()


def _iso(ts) -> str:
    return pd.Timestamp(ts).isoformat()


def _trade_dict(t: Trade) -> dict:
    d = asdict(t)
    d["entry_ts"] = _iso(t.entry_ts)
    d["exit_ts"] = _iso(t.exit_ts)
    return d


def _equity_dict(p: EquityPoint) -> dict:
    d = asdict(p)
    d["ts"] = _iso(p.ts)
    return d


def run_and_store_backtest(
    db: Session, provider: MarketDataProvider, req: BacktestRunRequest
) -> Backtest:
    symbol_a, symbol_b = req.symbol_a.strip().upper(), req.symbol_b.strip().upper()
    if symbol_a == symbol_b:
        raise ValueError("symbol_a and symbol_b must differ")

    end = req.end or date.today()
    start = req.start or (end - timedelta(days=730))
    if start > end:
        raise ValueError("start must be <= end")

    bars_a = provider.get_historical_bars(symbol_a, start, end)
    bars_b = provider.get_historical_bars(symbol_b, start, end)
    if not bars_a:
        raise ValueError(f"No price data for {symbol_a!r}")
    if not bars_b:
        raise ValueError(f"No price data for {symbol_b!r}")

    a, b = _closes_by_ts(bars_a), _closes_by_ts(bars_b)

    params = BacktestParams(
        window=req.window,
        entry_z=req.entry_z,
        exit_z=req.exit_z,
        stop_z=req.stop_z,
        max_holding_period=req.max_holding_period,
        initial_capital=req.initial_capital,
        position_size_pct=req.position_size_pct,
        transaction_cost_bps=req.transaction_cost_bps,
        slippage_bps=req.slippage_bps,
    )
    result = run_pairs_backtest(a, b, params)

    row = Backtest(
        name=req.name,
        symbol_a=symbol_a,
        symbol_b=symbol_b,
        start=start,
        end=end,
        params=asdict(params),
        metrics=result.metrics,
        equity_curve=[_equity_dict(p) for p in result.equity_curve],
        trades=[_trade_dict(t) for t in result.trades],
        warnings=result.warnings,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row
