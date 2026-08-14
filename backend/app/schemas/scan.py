from pydantic import BaseModel


class PairScanResult(BaseModel):
    symbol_a: str
    symbol_b: str
    n_bars: int

    correlation: float
    rolling_correlation_stability: float

    hedge_ratio: float

    is_cointegrated: bool
    cointegration_p_value: float

    is_stationary_spread: bool
    adf_p_value: float

    current_zscore: float
    max_abs_zscore: float

    half_life: float | None


class ScanResponse(BaseModel):
    universe: list[str]
    window: int
    results: list[PairScanResult]
    skipped: list[str]
