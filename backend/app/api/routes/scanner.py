from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.watchlist import Watchlist
from app.providers.registry import get_provider
from app.schemas.scan import ScanResponse
from app.services.scanner import scan_universe
from app.services.universe import default_universe

router = APIRouter()


@router.get("/scanner", response_model=ScanResponse)
def get_scan(
    symbols: str | None = Query(
        default=None, description="comma-separated symbols; defaults to the built-in mock universe"
    ),
    watchlist_id: int | None = Query(default=None),
    start: date | None = Query(default=None),
    end: date | None = Query(default=None),
    window: int = Query(default=30, ge=3, le=250),
    db: Session = Depends(get_db),
) -> ScanResponse:
    if symbols:
        universe = [s.strip() for s in symbols.split(",") if s.strip()]
    elif watchlist_id is not None:
        watchlist = db.get(Watchlist, watchlist_id)
        if watchlist is None:
            raise HTTPException(status_code=404, detail="watchlist not found")
        universe = [item.symbol for item in watchlist.items]
    else:
        universe = default_universe()

    end = end or date.today()
    start = start or (end - timedelta(days=365))
    if start > end:
        raise HTTPException(status_code=400, detail="start must be <= end")

    provider = get_provider()
    try:
        outcome = scan_universe(provider, universe, start, end, window)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return ScanResponse(
        universe=sorted({s.strip().upper() for s in universe if s.strip()}),
        window=window,
        results=outcome.results,
        skipped=outcome.skipped,
    )
