from datetime import date, timedelta

from fastapi import APIRouter, HTTPException, Query

from app.providers.registry import get_provider
from app.schemas.stat_arb import (
    BasketHedgeResponse,
    BasketHedgeRunRequest,
    KalmanResponse,
    KalmanRunRequest,
    PCARunRequest,
    PCAResponse,
    VolRelativeValueResponse,
)
from app.services import stat_arb_lab_service as service
from app.services.universe import default_universe

router = APIRouter()

DEFAULT_LOOKBACK_DAYS = 365


def _default_range(start: date | None, end: date | None) -> tuple[date, date]:
    end = end or date.today()
    start = start or (end - timedelta(days=DEFAULT_LOOKBACK_DAYS))
    if start > end:
        raise HTTPException(status_code=400, detail="start must be <= end")
    return start, end


@router.post("/stat-arb/pca", response_model=PCAResponse)
def post_pca(body: PCARunRequest) -> PCAResponse:
    start, end = _default_range(body.start, body.end)
    provider = get_provider()
    try:
        return service.run_pca(provider, body.symbols, start, end, body.n_components)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/stat-arb/kalman-hedge", response_model=KalmanResponse)
def post_kalman_hedge(body: KalmanRunRequest) -> KalmanResponse:
    start, end = _default_range(body.start, body.end)
    provider = get_provider()
    try:
        return service.run_kalman_hedge(
            provider, body.symbol_a, body.symbol_b, start, end, body.delta, body.observation_variance
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/stat-arb/basket-hedge", response_model=BasketHedgeResponse)
def post_basket_hedge(body: BasketHedgeRunRequest) -> BasketHedgeResponse:
    start, end = _default_range(body.start, body.end)
    provider = get_provider()
    try:
        return service.run_basket_hedge(provider, body.target_symbol, body.basket_symbols, start, end)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/stat-arb/vol-relative-value", response_model=VolRelativeValueResponse)
def get_vol_relative_value(
    symbols: str | None = Query(default=None, description="comma-separated; defaults to the built-in mock universe"),
    as_of: date | None = Query(default=None),
) -> VolRelativeValueResponse:
    symbol_list = [s.strip() for s in symbols.split(",") if s.strip()] if symbols else default_universe()
    provider = get_provider()
    try:
        return service.vol_relative_value_scan(provider, symbol_list, as_of=as_of)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
