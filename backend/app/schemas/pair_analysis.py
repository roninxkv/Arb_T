from datetime import date, datetime
from typing import Any

from pydantic import BaseModel


class PricePoint(BaseModel):
    ts: datetime
    close: float


class SeriesPoint(BaseModel):
    ts: datetime
    value: float


class StatResultRead(BaseModel):
    result: Any
    interpretation: str
    statistics: dict[str, float]
    significance: dict[str, Any]
    warnings: list[str]
    assumptions: list[str]


class PairAnalysisResponse(BaseModel):
    symbol_a: str
    symbol_b: str
    start: date
    end: date
    window: int

    prices_a: list[PricePoint]
    prices_b: list[PricePoint]

    correlation: float
    rolling_correlation: list[SeriesPoint]

    hedge_ratio: float
    rolling_hedge_ratio: list[SeriesPoint]

    spread: list[SeriesPoint]
    zscore: list[SeriesPoint]

    cointegration: StatResultRead
    adf_on_spread: StatResultRead
    half_life: StatResultRead

    warnings: list[str]
