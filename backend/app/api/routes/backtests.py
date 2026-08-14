from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.backtest import Backtest
from app.providers.registry import get_provider
from app.schemas.backtest import BacktestRead, BacktestRunRequest, BacktestSummary
from app.services.backtest_service import run_and_store_backtest

router = APIRouter()


@router.get("/backtests", response_model=list[BacktestSummary])
def list_backtests(db: Session = Depends(get_db)) -> list[BacktestSummary]:
    return list(db.query(Backtest).order_by(Backtest.created_at.desc()).all())


@router.post("/backtests", response_model=BacktestRead, status_code=201)
def create_backtest(body: BacktestRunRequest, db: Session = Depends(get_db)) -> BacktestRead:
    provider = get_provider()
    try:
        row = run_and_store_backtest(db, provider, body)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return row


@router.get("/backtests/{backtest_id}", response_model=BacktestRead)
def get_backtest(backtest_id: int, db: Session = Depends(get_db)) -> BacktestRead:
    row = db.get(Backtest, backtest_id)
    if row is None:
        raise HTTPException(status_code=404, detail="backtest not found")
    return row
