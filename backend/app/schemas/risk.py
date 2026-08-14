from datetime import date
from typing import Any

from pydantic import BaseModel

from app.schemas.pair_analysis import StatResultRead


class RiskEquityPoint(BaseModel):
    ts: date
    equity: float
    drawdown: float


class RiskDashboardResponse(BaseModel):
    account_name: str
    as_of: date
    benchmark_symbol: str

    gross_exposure: float
    net_exposure: float
    concentration: dict[str, Any]

    portfolio_beta: float | None
    portfolio_volatility: float | None
    var_95: StatResultRead | None

    equity_curve: list[RiskEquityPoint]
    max_drawdown: float | None

    neutrality: dict[str, Any] | None

    warnings: list[str]
