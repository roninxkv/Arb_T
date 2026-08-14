from datetime import date
from typing import Literal

from pydantic import BaseModel

StrategyName = Literal[
    "vertical_spread",
    "straddle",
    "strangle",
    "butterfly",
    "iron_condor",
    "collar",
    "covered_call",
    "cash_secured_put",
    "calendar_spread",
    "diagonal_spread",
]


class StrategyBuildRequest(BaseModel):
    symbol: str
    strategy: StrategyName
    as_of: date | None = None
    expiration: date | None = None
    near_expiration: date | None = None
    far_expiration: date | None = None
    strikes: dict[str, float] = {}
    option_type: Literal["call", "put"] | None = None
    direction: Literal["long", "short"] = "long"
    stock_entry_price: float | None = None
    shares: int = 100


class LegRead(BaseModel):
    kind: Literal["option", "stock"]
    option_type: str | None = None
    strike: float | None = None
    expiration: date | None = None
    direction: str
    entry_price: float
    quantity: int
    entry_iv: float | None = None


class PayoffPointRead(BaseModel):
    spot: float
    pnl: float


class PortfolioGreeksRead(BaseModel):
    delta: float
    gamma: float
    theta: float
    vega: float
    rho: float


class StrategyAnalysisResponse(BaseModel):
    symbol: str
    strategy: str
    strategy_type: str | None
    spot: float
    trade_date: date
    legs: list[LegRead]
    net_cost: float
    max_profit: float | None
    max_loss: float | None
    breakevens: list[float]
    greeks: PortfolioGreeksRead
    payoff_at_expiration: list[PayoffPointRead]
    expiration_view: date
    warnings: list[str]
    assumptions: list[str]


class StrategyCatalogEntry(BaseModel):
    name: StrategyName
    strategy_type: str
    required_strikes: list[str]
    needs_option_type: bool
    needs_direction: bool
    needs_stock_entry_price: bool
    needs_two_expirations: bool
    description: str
