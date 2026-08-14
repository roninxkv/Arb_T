from datetime import date, timedelta
from itertools import combinations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.signal import Signal
from app.models.watchlist import Watchlist
from app.providers.registry import get_provider
from app.schemas.signal import SignalRead, SignalRefreshRequest
from app.services.signal_engine import refresh_signals
from app.services.universe import default_universe

router = APIRouter()


@router.get("/signals", response_model=list[SignalRead])
def list_signals(
    status: str | None = Query(default=None), db: Session = Depends(get_db)
) -> list[SignalRead]:
    q = db.query(Signal)
    if status:
        q = q.filter(Signal.status == status)
    return list(q.order_by(Signal.updated_at.desc()).all())


@router.post("/signals/refresh", response_model=list[SignalRead])
def refresh(body: SignalRefreshRequest, db: Session = Depends(get_db)) -> list[SignalRead]:
    if body.pairs:
        pairs = body.pairs
    elif body.watchlist:
        watchlist = db.query(Watchlist).filter_by(name=body.watchlist).one_or_none()
        if watchlist is None:
            raise HTTPException(status_code=404, detail=f"watchlist {body.watchlist!r} not found")
        symbols = sorted(item.symbol for item in watchlist.items)
        pairs = list(combinations(symbols, 2))
    else:
        pairs = list(combinations(default_universe(), 2))

    if not pairs:
        raise HTTPException(status_code=400, detail="no pairs to evaluate")

    end = body.end or date.today()
    start = body.start or (end - timedelta(days=365))
    if start > end:
        raise HTTPException(status_code=400, detail="start must be <= end")

    provider = get_provider()
    try:
        rows = refresh_signals(
            db,
            provider,
            pairs,
            start,
            end,
            window=body.window,
            candidate_z=body.candidate_z,
            entry_z=body.entry_z,
            exit_z=body.exit_z,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return rows
