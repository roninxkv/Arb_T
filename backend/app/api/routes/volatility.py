from datetime import date

from fastapi import APIRouter, HTTPException, Query

from app.providers.registry import get_provider
from app.schemas.volatility import DispersionResponse, SkewResponse, TermStructureResponse, VolatilitySummaryResponse
from app.services import volatility_service as service
from app.services.universe import DEFAULT_SECTORS

router = APIRouter()

DEFAULT_DISPERSION_INDEX = "SPY"
DEFAULT_DISPERSION_COMPONENTS = DEFAULT_SECTORS["mega_cap_tech"]


@router.get("/volatility/summary", response_model=VolatilitySummaryResponse)
def get_volatility_summary(
    symbol: str = Query(...), as_of: date | None = Query(default=None)
) -> VolatilitySummaryResponse:
    provider = get_provider()
    try:
        return service.summary(provider, symbol, as_of=as_of)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/volatility/term-structure", response_model=TermStructureResponse)
def get_term_structure(
    symbol: str = Query(...), as_of: date | None = Query(default=None)
) -> TermStructureResponse:
    provider = get_provider()
    try:
        return service.term_structure(provider, symbol, as_of=as_of)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/volatility/skew", response_model=SkewResponse)
def get_skew(
    symbol: str = Query(...),
    expiration: date = Query(...),
    as_of: date | None = Query(default=None),
) -> SkewResponse:
    provider = get_provider()
    try:
        return service.skew(provider, symbol, expiration=expiration, as_of=as_of)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/volatility/dispersion", response_model=DispersionResponse)
def get_dispersion(
    index: str = Query(default=DEFAULT_DISPERSION_INDEX),
    components: str = Query(default=",".join(DEFAULT_DISPERSION_COMPONENTS)),
    weights: str | None = Query(default=None, description="comma-separated, same order as components"),
    as_of: date | None = Query(default=None),
) -> DispersionResponse:
    component_symbols = [s.strip() for s in components.split(",") if s.strip()]
    parsed_weights = None
    if weights:
        weight_values = [float(w.strip()) for w in weights.split(",") if w.strip()]
        if len(weight_values) != len(component_symbols):
            raise HTTPException(status_code=400, detail="weights must have the same length as components")
        parsed_weights = dict(zip((s.upper() for s in component_symbols), weight_values))

    provider = get_provider()
    try:
        return service.dispersion(
            provider, index, component_symbols, weights=parsed_weights, as_of=as_of
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
