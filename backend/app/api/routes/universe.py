from fastapi import APIRouter

from app.schemas.watchlist import UniverseInfo
from app.services.universe import DEFAULT_SECTORS, default_universe

router = APIRouter()


@router.get("/universe", response_model=UniverseInfo)
def get_universe() -> UniverseInfo:
    return UniverseInfo(default_symbols=default_universe(), sectors=DEFAULT_SECTORS)
