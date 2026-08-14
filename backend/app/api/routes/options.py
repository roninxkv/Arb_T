from datetime import date

from fastapi import APIRouter, HTTPException, Query

from app.providers.registry import get_provider
from app.schemas.options import OptionChainResponse
from app.services.options_service import get_chain

router = APIRouter()


@router.get("/options/chain", response_model=OptionChainResponse)
def get_option_chain(
    symbol: str = Query(...),
    as_of: date | None = Query(default=None),
    expiration: date | None = Query(default=None),
) -> OptionChainResponse:
    provider = get_provider()
    try:
        return get_chain(provider, symbol, as_of=as_of, expiration=expiration)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
