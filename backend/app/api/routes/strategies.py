from fastapi import APIRouter, HTTPException

from app.providers.registry import get_provider
from app.schemas.strategy import StrategyAnalysisResponse, StrategyBuildRequest, StrategyCatalogEntry
from app.services.strategy_service import CATALOG, build_strategy

router = APIRouter()


@router.get("/strategies/catalog", response_model=list[StrategyCatalogEntry])
def get_catalog() -> list[StrategyCatalogEntry]:
    return CATALOG


@router.post("/strategies/build", response_model=StrategyAnalysisResponse)
def post_build_strategy(body: StrategyBuildRequest) -> StrategyAnalysisResponse:
    provider = get_provider()
    try:
        return build_strategy(provider, body)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
