from fastapi import APIRouter, Query

from app.providers.registry import get_provider
from app.schemas.ticker import SymbolInfo

router = APIRouter()


@router.get("/tickers/search", response_model=list[SymbolInfo])
def search_tickers(q: str = Query(..., min_length=1)) -> list[SymbolInfo]:
    provider = get_provider()
    results = provider.search_symbols(q)
    return [
        SymbolInfo(
            symbol=r.symbol, name=r.name, asset_class=r.asset_class, exchange=r.exchange
        )
        for r in results
    ]
