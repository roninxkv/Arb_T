from datetime import date, timedelta

from fastapi import APIRouter, HTTPException, Query

from app.providers.base import Timeframe
from app.providers.registry import get_provider
from app.schemas.price_bar import PriceBarRead

router = APIRouter()


@router.get("/prices/{symbol}", response_model=list[PriceBarRead])
def get_prices(
    symbol: str,
    timeframe: Timeframe = "1d",
    start: date | None = Query(default=None),
    end: date | None = Query(default=None),
) -> list[PriceBarRead]:
    end = end or date.today()
    start = start or (end - timedelta(days=180))
    if start > end:
        raise HTTPException(status_code=400, detail="start must be <= end")

    provider = get_provider()
    bars = provider.get_historical_bars(symbol, start, end, timeframe)
    if not bars:
        raise HTTPException(status_code=404, detail=f"No price data for {symbol!r}")

    return [
        PriceBarRead(
            ts=b.ts,
            timeframe=timeframe,
            open=b.open,
            high=b.high,
            low=b.low,
            close=b.close,
            volume=b.volume,
            source=b.source,
        )
        for b in bars
    ]
