from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class SignalRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    strategy: str
    symbol_a: str
    symbol_b: str
    status: str
    signal_type: str | None
    signal_strength: float | None
    confidence: float | None
    entry_condition: str | None
    exit_condition: str | None
    current_values: dict[str, Any]
    historical_context: dict[str, Any]
    risk_factors: list[Any]
    evidence: dict[str, Any]
    created_at: datetime
    updated_at: datetime


class SignalRefreshRequest(BaseModel):
    pairs: list[tuple[str, str]] | None = None
    watchlist: str | None = None
    start: date | None = None
    end: date | None = None
    window: int = 30
    candidate_z: float = 1.5
    entry_z: float = 2.0
    exit_z: float = 0.5
