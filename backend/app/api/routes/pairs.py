from datetime import date, timedelta

from fastapi import APIRouter, HTTPException, Query

from app.providers.registry import get_provider
from app.schemas.pair_analysis import PairAnalysisResponse
from app.services.pair_analysis import analyze_pair

router = APIRouter()


@router.get("/pairs/analyze", response_model=PairAnalysisResponse)
def get_pair_analysis(
    symbol_a: str = Query(...),
    symbol_b: str = Query(...),
    start: date | None = Query(default=None),
    end: date | None = Query(default=None),
    window: int = Query(default=30, ge=3, le=250),
) -> PairAnalysisResponse:
    if symbol_a.strip().upper() == symbol_b.strip().upper():
        raise HTTPException(status_code=400, detail="symbol_a and symbol_b must differ")

    end = end or date.today()
    start = start or (end - timedelta(days=180))
    if start > end:
        raise HTTPException(status_code=400, detail="start must be <= end")

    provider = get_provider()
    try:
        return analyze_pair(provider, symbol_a, symbol_b, start, end, window)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
