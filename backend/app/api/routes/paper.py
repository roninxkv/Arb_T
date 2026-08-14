from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.providers.registry import get_provider
from app.schemas.paper import OrderRead, OrderRequest, PortfolioSummaryResponse
from app.services import paper_broker as service

router = APIRouter()


@router.get("/paper/portfolio", response_model=PortfolioSummaryResponse)
def get_portfolio(account: str = Query(default="default"), db: Session = Depends(get_db)) -> PortfolioSummaryResponse:
    acct = service.get_or_create_account(db, account)
    provider = get_provider()
    return service.portfolio_summary(db, provider, acct)


@router.get("/paper/orders", response_model=list[OrderRead])
def list_orders(account: str = Query(default="default"), db: Session = Depends(get_db)) -> list[OrderRead]:
    acct = service.get_or_create_account(db, account)
    return service.get_orders(db, acct)


@router.post("/paper/orders", response_model=OrderRead, status_code=201)
def create_order(
    body: OrderRequest, account: str = Query(default="default"), db: Session = Depends(get_db)
) -> OrderRead:
    acct = service.get_or_create_account(db, account)
    provider = get_provider()
    try:
        return service.place_order(
            db, provider, acct, body.symbol, body.side, body.quantity, body.order_type, body.limit_price
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/paper/orders/{order_id}/cancel", response_model=OrderRead)
def cancel_order(order_id: int, account: str = Query(default="default"), db: Session = Depends(get_db)) -> OrderRead:
    acct = service.get_or_create_account(db, account)
    try:
        return service.cancel_order(db, acct, order_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/paper/orders/process-pending", response_model=list[OrderRead])
def process_pending(account: str = Query(default="default"), db: Session = Depends(get_db)) -> list[OrderRead]:
    acct = service.get_or_create_account(db, account)
    provider = get_provider()
    return service.process_pending_orders(db, provider, acct)
