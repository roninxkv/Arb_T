from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class BacktestRunRequest(BaseModel):
    symbol_a: str
    symbol_b: str
    start: date | None = None
    end: date | None = None
    name: str | None = None

    window: int = 30
    entry_z: float = 2.0
    exit_z: float = 0.5
    stop_z: float = 4.0
    max_holding_period: int | None = None
    initial_capital: float = 100_000.0
    position_size_pct: float = 0.10
    transaction_cost_bps: float = 5.0
    slippage_bps: float = 5.0


class BacktestRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str | None
    symbol_a: str
    symbol_b: str
    start: date
    end: date
    params: dict[str, Any]
    metrics: dict[str, float]
    equity_curve: list[dict[str, Any]]
    trades: list[dict[str, Any]]
    warnings: list[str]
    created_at: datetime


class BacktestSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str | None
    symbol_a: str
    symbol_b: str
    start: date
    end: date
    metrics: dict[str, float]
    created_at: datetime
