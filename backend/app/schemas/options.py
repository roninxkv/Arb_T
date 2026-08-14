from datetime import date

from pydantic import BaseModel


class OptionContractRead(BaseModel):
    symbol: str
    expiration: date
    strike: float
    option_type: str
    bid: float
    ask: float
    mid: float
    last: float | None
    volume: int | None
    open_interest: int | None
    implied_volatility: float | None
    delta: float | None
    gamma: float | None
    theta: float | None
    vega: float | None
    rho: float | None
    moneyness: float
    intrinsic_value: float
    extrinsic_value: float | None
    breakeven: float
    days_to_expiry: int


class OptionChainResponse(BaseModel):
    symbol: str
    as_of: date
    spot: float
    risk_free_rate: float
    expirations: list[date]
    contracts: list[OptionContractRead]
    warnings: list[str]
