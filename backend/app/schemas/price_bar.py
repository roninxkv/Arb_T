from datetime import datetime

from pydantic import BaseModel, ConfigDict


class PriceBarRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    ts: datetime
    timeframe: str
    open: float
    high: float
    low: float
    close: float
    volume: int | None = None
    source: str
