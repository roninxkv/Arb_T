from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.watchlist import Watchlist, WatchlistItem
from app.schemas.watchlist import WatchlistCreate, WatchlistRead

router = APIRouter()


def _to_read(w: Watchlist) -> WatchlistRead:
    return WatchlistRead(
        id=w.id,
        name=w.name,
        symbols=sorted(item.symbol for item in w.items),
        created_at=w.created_at,
    )


@router.get("/watchlists", response_model=list[WatchlistRead])
def list_watchlists(db: Session = Depends(get_db)) -> list[WatchlistRead]:
    return [_to_read(w) for w in db.query(Watchlist).order_by(Watchlist.name).all()]


@router.post("/watchlists", response_model=WatchlistRead, status_code=201)
def create_watchlist(body: WatchlistCreate, db: Session = Depends(get_db)) -> WatchlistRead:
    name = body.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="name is required")

    symbols = sorted({s.strip().upper() for s in body.symbols if s.strip()})
    watchlist = Watchlist(name=name, items=[WatchlistItem(symbol=s) for s in symbols])
    db.add(watchlist)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=f"watchlist {name!r} already exists") from exc
    db.refresh(watchlist)
    return _to_read(watchlist)


@router.get("/watchlists/{watchlist_id}", response_model=WatchlistRead)
def get_watchlist(watchlist_id: int, db: Session = Depends(get_db)) -> WatchlistRead:
    watchlist = db.get(Watchlist, watchlist_id)
    if watchlist is None:
        raise HTTPException(status_code=404, detail="watchlist not found")
    return _to_read(watchlist)


@router.put("/watchlists/{watchlist_id}", response_model=WatchlistRead)
def replace_watchlist_symbols(
    watchlist_id: int, body: WatchlistCreate, db: Session = Depends(get_db)
) -> WatchlistRead:
    watchlist = db.get(Watchlist, watchlist_id)
    if watchlist is None:
        raise HTTPException(status_code=404, detail="watchlist not found")

    name = body.name.strip()
    if name:
        watchlist.name = name
    symbols = sorted({s.strip().upper() for s in body.symbols if s.strip()})
    watchlist.items = [WatchlistItem(symbol=s) for s in symbols]
    db.commit()
    db.refresh(watchlist)
    return _to_read(watchlist)


@router.delete("/watchlists/{watchlist_id}", status_code=204)
def delete_watchlist(watchlist_id: int, db: Session = Depends(get_db)) -> None:
    watchlist = db.get(Watchlist, watchlist_id)
    if watchlist is None:
        raise HTTPException(status_code=404, detail="watchlist not found")
    db.delete(watchlist)
    db.commit()
