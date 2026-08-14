"""Simulated broker: places orders against the provider's live mock quote,
fills them (market orders fill immediately; limit orders fill only if the
quote already crosses, or later via `process_pending_orders`), and keeps
positions/cash in sync via the pure accounting engine in `app/paper/`.
Clearly separated from research signals (see PROJECT_SPEC.md 5.13) — never
real money, never live order routing (see CLAUDE.md).
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.paper import PaperAccount, PaperFill, PaperOrder, PaperPosition
from app.paper.accounting import PositionState, apply_fill, unrealized_pnl
from app.providers.base import MarketDataProvider
from app.schemas.paper import PortfolioSummaryResponse, PositionRead

DEFAULT_INITIAL_CASH = 100_000.0


def get_or_create_account(db: Session, name: str = "default", initial_cash: float = DEFAULT_INITIAL_CASH) -> PaperAccount:
    account = db.query(PaperAccount).filter_by(name=name).one_or_none()
    if account is not None:
        return account
    account = PaperAccount(name=name, initial_cash=initial_cash, cash=initial_cash)
    db.add(account)
    try:
        db.commit()
    except IntegrityError:
        # another concurrent request created the same account first (the
        # frontend fires several requests in parallel on page load) — that's
        # fine, just fetch what it created.
        db.rollback()
        account = db.query(PaperAccount).filter_by(name=name).one()
        return account
    db.refresh(account)
    return account


def _get_or_create_position(db: Session, account: PaperAccount, symbol: str) -> PaperPosition:
    position = db.query(PaperPosition).filter_by(account_id=account.id, symbol=symbol).one_or_none()
    if position is not None:
        return position
    position = PaperPosition(account_id=account.id, symbol=symbol, quantity=0.0, avg_cost=0.0, realized_pnl=0.0)
    db.add(position)
    db.flush()
    return position


def _try_fill_price(
    provider: MarketDataProvider, symbol: str, side: str, order_type: str, limit_price: float | None
) -> float | None:
    quote = provider.get_latest_quote(symbol)
    if quote is None:
        raise ValueError(f"no price data for {symbol!r}")
    if order_type == "market":
        return quote.price
    if side == "buy" and quote.price <= limit_price:
        return quote.price
    if side == "sell" and quote.price >= limit_price:
        return quote.price
    return None


def _execute_fill(db: Session, account: PaperAccount, order: PaperOrder, fill_price: float) -> None:
    position = _get_or_create_position(db, account, order.symbol)
    result = apply_fill(
        PositionState(quantity=position.quantity, avg_cost=position.avg_cost), order.side, order.quantity, fill_price
    )

    position.quantity = result.new_position.quantity
    position.avg_cost = result.new_position.avg_cost
    position.realized_pnl += result.realized_pnl
    account.cash += result.cash_delta

    db.add(
        PaperFill(
            order_id=order.id,
            account_id=account.id,
            symbol=order.symbol,
            side=order.side,
            quantity=order.quantity,
            price=fill_price,
            realized_pnl=result.realized_pnl,
        )
    )
    order.status = "filled"
    order.fill_price = fill_price
    order.filled_at = datetime.now(timezone.utc)


def place_order(
    db: Session,
    provider: MarketDataProvider,
    account: PaperAccount,
    symbol: str,
    side: str,
    quantity: float,
    order_type: str = "market",
    limit_price: float | None = None,
) -> PaperOrder:
    symbol = symbol.strip().upper()
    if quantity <= 0:
        raise ValueError("quantity must be positive")
    if side not in ("buy", "sell"):
        raise ValueError("side must be 'buy' or 'sell'")
    if order_type not in ("market", "limit"):
        raise ValueError("order_type must be 'market' or 'limit'")
    if order_type == "limit" and limit_price is None:
        raise ValueError("limit_price is required for limit orders")
    # short selling is allowed with no explicit borrow/margin check — this is
    # a research tool, not a real brokerage margin engine.

    fill_price = _try_fill_price(provider, symbol, side, order_type, limit_price)

    order = PaperOrder(
        account_id=account.id,
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=quantity,
        limit_price=limit_price,
        status="pending",
    )
    db.add(order)
    db.flush()

    if fill_price is not None:
        _execute_fill(db, account, order, fill_price)

    db.commit()
    db.refresh(order)
    return order


def process_pending_orders(db: Session, provider: MarketDataProvider, account: PaperAccount) -> list[PaperOrder]:
    pending = db.query(PaperOrder).filter_by(account_id=account.id, status="pending").all()
    filled: list[PaperOrder] = []
    for order in pending:
        fill_price = _try_fill_price(provider, order.symbol, order.side, order.order_type, order.limit_price)
        if fill_price is not None:
            _execute_fill(db, account, order, fill_price)
            filled.append(order)
    db.commit()
    for order in filled:
        db.refresh(order)
    return filled


def cancel_order(db: Session, account: PaperAccount, order_id: int) -> PaperOrder:
    order = db.get(PaperOrder, order_id)
    if order is None or order.account_id != account.id:
        raise ValueError(f"order {order_id} not found")
    if order.status != "pending":
        raise ValueError(f"only pending orders can be cancelled (status={order.status!r})")
    order.status = "cancelled"
    db.commit()
    db.refresh(order)
    return order


def get_positions(db: Session, account: PaperAccount) -> list[PaperPosition]:
    return (
        db.query(PaperPosition)
        .filter_by(account_id=account.id)
        .filter(PaperPosition.quantity != 0)
        .order_by(PaperPosition.symbol)
        .all()
    )


def get_orders(db: Session, account: PaperAccount) -> list[PaperOrder]:
    # order by id, not created_at: SQLite's timestamp resolution can tie
    # orders placed within the same request burst, but id is always
    # monotonic with insertion order.
    return db.query(PaperOrder).filter_by(account_id=account.id).order_by(PaperOrder.id.desc()).all()


def portfolio_summary(db: Session, provider: MarketDataProvider, account: PaperAccount) -> PortfolioSummaryResponse:
    positions = get_positions(db, account)
    reads: list[PositionRead] = []
    total_mv = 0.0
    total_unrealized = 0.0
    total_realized = sum(p.realized_pnl for p in db.query(PaperPosition).filter_by(account_id=account.id).all())

    for position in positions:
        quote = provider.get_latest_quote(position.symbol)
        current_price = quote.price if quote else position.avg_cost
        market_value = position.quantity * current_price
        state = PositionState(quantity=position.quantity, avg_cost=position.avg_cost)
        unrealized = unrealized_pnl(state, current_price)

        total_mv += market_value
        total_unrealized += unrealized

        reads.append(
            PositionRead(
                symbol=position.symbol,
                quantity=position.quantity,
                avg_cost=position.avg_cost,
                current_price=current_price,
                market_value=market_value,
                unrealized_pnl=unrealized,
                realized_pnl=position.realized_pnl,
            )
        )

    gross = sum(abs(r.market_value) for r in reads)
    net = sum(r.market_value for r in reads)
    total_equity = account.cash + total_mv
    total_return_pct = (total_equity - account.initial_cash) / account.initial_cash if account.initial_cash else 0.0

    return PortfolioSummaryResponse(
        account_name=account.name,
        cash=account.cash,
        initial_cash=account.initial_cash,
        positions=reads,
        gross_exposure=gross,
        net_exposure=net,
        total_market_value=total_mv,
        total_unrealized_pnl=total_unrealized,
        total_realized_pnl=total_realized,
        total_equity=total_equity,
        total_return_pct=total_return_pct,
    )
