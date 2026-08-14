from datetime import date

from pydantic import BaseModel

from app.schemas.pair_analysis import StatResultRead


class SurfacePoint(BaseModel):
    x: float
    y: float


class TermStructureResponse(BaseModel):
    symbol: str
    as_of: date
    points: list[SurfacePoint]  # x = years to expiry, y = ATM implied vol
    fit: StatResultRead


class SkewResponse(BaseModel):
    symbol: str
    expiration: date
    as_of: date
    points: list[SurfacePoint]  # x = log-moneyness, y = implied vol
    fit: StatResultRead


class VolatilitySummaryResponse(BaseModel):
    symbol: str
    as_of: date
    current_iv: float
    current_rv: float
    iv_vs_rv: dict[str, float]
    iv_percentile: float
    iv_rank: float | None
    regime: StatResultRead | None
    warnings: list[str]


class DispersionResponse(BaseModel):
    index_symbol: str
    component_symbols: list[str]
    weights: dict[str, float]
    fit: StatResultRead
