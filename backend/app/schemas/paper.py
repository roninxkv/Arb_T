from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class OrderRequest(BaseModel):
    symbol: str
    side: Literal["buy", "sell"]
    quantity: float
    order_type: Literal["market", "limit"] = "market"
    limit_price: float | None = None


class OrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    symbol: str
    side: str
    order_type: str
    quantity: float
    limit_price: float | None
    status: str
    fill_price: float | None
    created_at: datetime
    filled_at: datetime | None


class PositionRead(BaseModel):
    symbol: str
    quantity: float
    avg_cost: float
    current_price: float
    market_value: float
    unrealized_pnl: float
    realized_pnl: float


class PortfolioSummaryResponse(BaseModel):
    account_name: str
    cash: float
    initial_cash: float
    positions: list[PositionRead]
    gross_exposure: float
    net_exposure: float
    total_market_value: float
    total_unrealized_pnl: float
    total_realized_pnl: float
    total_equity: float
    total_return_pct: float
