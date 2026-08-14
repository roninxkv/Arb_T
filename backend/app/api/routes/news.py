from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.watchlist import Watchlist
from app.providers.registry import get_provider
from app.schemas.news import NewsArticleRead
from app.services.news_service import ingest_news, list_news
from app.services.universe import default_universe

router = APIRouter()


@router.get("/news", response_model=list[NewsArticleRead])
def get_news(
    symbols: str | None = Query(default=None, description="comma-separated symbols"),
    watchlist_id: int | None = Query(default=None),
    symbol_a: str | None = Query(default=None, description="pair leg A"),
    symbol_b: str | None = Query(default=None, description="pair leg B"),
    since: date | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> list[NewsArticleRead]:
    if symbols:
        symbol_list = [s.strip() for s in symbols.split(",") if s.strip()]
    elif watchlist_id is not None:
        watchlist = db.get(Watchlist, watchlist_id)
        if watchlist is None:
            raise HTTPException(status_code=404, detail="watchlist not found")
        symbol_list = [item.symbol for item in watchlist.items]
    elif symbol_a and symbol_b:
        symbol_list = [symbol_a, symbol_b]
    else:
        symbol_list = default_universe()

    provider = get_provider()
    ingest_news(db, provider, symbol_list, since=since)
    return list_news(db, symbol_list, limit=limit)
