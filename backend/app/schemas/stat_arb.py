from datetime import date, datetime

from pydantic import BaseModel

from app.schemas.pair_analysis import SeriesPoint, StatResultRead


class PCARunRequest(BaseModel):
    symbols: list[str]
    start: date | None = None
    end: date | None = None
    n_components: int | None = None


class PCAFactorPoint(BaseModel):
    ts: datetime
    values: dict[str, float]  # PC1, PC2, ... -> value at this date


class PCAResponse(BaseModel):
    symbols: list[str]
    n_components: int
    explained_variance_ratio: list[float]
    cumulative_variance_ratio: list[float]
    loadings: dict[str, list[float]]
    factor_returns: list[PCAFactorPoint]
    warnings: list[str]


class KalmanRunRequest(BaseModel):
    symbol_a: str
    symbol_b: str
    start: date | None = None
    end: date | None = None
    delta: float = 1e-4
    observation_variance: float = 1e-3


class KalmanPoint(BaseModel):
    ts: datetime
    alpha: float
    beta: float
    zscore: float


class KalmanResponse(BaseModel):
    symbol_a: str
    symbol_b: str
    points: list[KalmanPoint]
    current_beta: float
    current_zscore: float
    assumptions: list[str]


class BasketHedgeRunRequest(BaseModel):
    target_symbol: str
    basket_symbols: list[str]
    start: date | None = None
    end: date | None = None


class BasketHedgeResponse(BaseModel):
    target_symbol: str
    basket_symbols: list[str]
    fit: StatResultRead
    spread: list[SeriesPoint]
    spread_stationarity: StatResultRead | None
    warnings: list[str]


class VolRelativeValueEntry(BaseModel):
    symbol: str
    current_iv: float
    current_rv: float
    iv_minus_rv: float
    iv_percentile: float


class VolRelativeValueResponse(BaseModel):
    universe: list[str]
    as_of: date
    results: list[VolRelativeValueEntry]
    skipped: list[str]
