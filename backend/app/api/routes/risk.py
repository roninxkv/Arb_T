from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.providers.registry import get_provider
from app.schemas.risk import RiskDashboardResponse
from app.services import paper_broker
from app.services.risk_service import compute_risk_dashboard

router = APIRouter()


@router.get("/risk/dashboard", response_model=RiskDashboardResponse)
def get_risk_dashboard(
    account: str = Query(default="default"),
    benchmark: str = Query(default="SPY"),
    lookback_days: int = Query(default=252, ge=20, le=1000),
    db: Session = Depends(get_db),
) -> RiskDashboardResponse:
    acct = paper_broker.get_or_create_account(db, account)
    provider = get_provider()
    return compute_risk_dashboard(db, provider, acct, benchmark_symbol=benchmark, lookback_days=lookback_days)
