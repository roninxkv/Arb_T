"""Risk dashboard: gross/net exposure, concentration, beta, volatility,
parametric VaR, drawdown, and neutrality checks for a paper account's
current positions (see PROJECT_SPEC.md 5.14). Equity curve/drawdown are
reconstructed from the account's fill history against historical bars —
not fabricated, computed from what was actually traded. Route handlers
stay thin (ARCHITECTURE.md 3).

Options Greeks exposure is intentionally not reported: the paper broker
only trades equities (see app/services/paper_broker.py), so there is
nothing to compute Greeks from — reported as unavailable, not guessed.
"""

from __future__ import annotations

from dataclasses import asdict
from datetime import date, datetime, timedelta, timezone

import pandas as pd
from sqlalchemy.orm import Session

from app.analytics.correlation import beta as compute_beta
from app.analytics.correlation import covariance
from app.analytics.risk import (
    concentration as compute_concentration,
)
from app.analytics.risk import (
    gross_exposure,
    max_drawdown,
    net_exposure,
    neutrality_checks,
    parametric_var,
    portfolio_beta,
    portfolio_volatility,
)
from app.analytics.timeseries import simple_returns
from app.analytics.types import StatResult
from app.models.paper import PaperAccount, PaperFill
from app.providers.base import MarketDataProvider
from app.schemas.pair_analysis import StatResultRead
from app.schemas.risk import RiskDashboardResponse, RiskEquityPoint
from app.services.paper_broker import get_positions
from app.services.universe import DEFAULT_SECTORS

MIN_RETURN_HISTORY = 20


def _to_stat_result_read(r: StatResult) -> StatResultRead:
    return StatResultRead(**asdict(r))


def _sector_of(symbol: str) -> str:
    for sector, symbols in DEFAULT_SECTORS.items():
        if symbol in symbols:
            return sector
    return "other"


def reconstruct_equity_curve(
    db: Session, provider: MarketDataProvider, account: PaperAccount
) -> pd.Series:
    """Replays every fill chronologically against historical closes to
    rebuild daily total equity (cash + mark-to-market) since the account's
    first fill. Days are the union of all involved symbols' trading days,
    forward/back-filled for symbols not yet or no longer held.
    """
    fills = (
        db.query(PaperFill).filter_by(account_id=account.id).order_by(PaperFill.filled_at).all()
    )
    if not fills:
        return pd.Series(dtype=float)

    # filled_at is stored in UTC (see paper_broker._execute_fill); the end
    # boundary must use the same clock, or "today" in a timezone behind UTC
    # can land before a fill that already happened (e.g. evening in US
    # timezones), inverting the range and silently producing zero points.
    start = fills[0].filled_at.date()
    end = datetime.now(timezone.utc).date()
    symbols = sorted({f.symbol for f in fills})

    price_series: dict[str, pd.Series] = {}
    for symbol in symbols:
        bars = provider.get_historical_bars(symbol, start, end)
        price_series[symbol] = pd.Series({b.ts.date(): b.close for b in bars}).sort_index()

    prices_df = pd.DataFrame(price_series).sort_index().ffill().bfill()
    if prices_df.empty:
        return pd.Series(dtype=float)

    cash = account.initial_cash
    qty = {symbol: 0.0 for symbol in symbols}
    fill_idx = 0
    cash_by_day: dict[date, float] = {}
    qty_by_day: dict[str, dict[date, float]] = {symbol: {} for symbol in symbols}

    for day in prices_df.index:
        while fill_idx < len(fills) and fills[fill_idx].filled_at.date() <= day:
            fill = fills[fill_idx]
            signed = fill.quantity if fill.side == "buy" else -fill.quantity
            cash -= signed * fill.price
            qty[fill.symbol] += signed
            fill_idx += 1
        cash_by_day[day] = cash
        for symbol in symbols:
            qty_by_day[symbol][day] = qty[symbol]

    equity = pd.Series(cash_by_day)
    for symbol in symbols:
        equity = equity.add(pd.Series(qty_by_day[symbol]) * prices_df[symbol], fill_value=0)

    return equity.sort_index()


def compute_risk_dashboard(
    db: Session,
    provider: MarketDataProvider,
    account: PaperAccount,
    benchmark_symbol: str = "SPY",
    lookback_days: int = 252,
) -> RiskDashboardResponse:
    positions = get_positions(db, account)
    warnings: list[str] = []

    market_values: dict[str, float] = {}
    for position in positions:
        quote = provider.get_latest_quote(position.symbol)
        current_price = quote.price if quote else position.avg_cost
        market_values[position.symbol] = position.quantity * current_price

    gross = gross_exposure(market_values)
    net = net_exposure(market_values)
    conc = compute_concentration(market_values)

    as_of = date.today()
    lookback_start = as_of - timedelta(days=lookback_days)

    pbeta: float | None = None
    pvol: float | None = None
    var_result: StatResultRead | None = None
    neutrality: dict | None = None

    if market_values:
        returns_by_symbol: dict[str, pd.Series] = {}
        for symbol in market_values:
            bars = provider.get_historical_bars(symbol, lookback_start, as_of)
            prices = pd.Series({b.ts: b.close for b in bars}).sort_index()
            returns_by_symbol[symbol] = simple_returns(prices)

        bench_bars = provider.get_historical_bars(benchmark_symbol, lookback_start, as_of)
        bench_prices = pd.Series({b.ts: b.close for b in bench_bars}).sort_index()
        bench_returns = simple_returns(bench_prices)

        if all(len(r) >= MIN_RETURN_HISTORY for r in returns_by_symbol.values()) and len(bench_returns) >= MIN_RETURN_HISTORY:
            symbol_betas = {s: compute_beta(r, bench_returns) for s, r in returns_by_symbol.items()}
            pbeta = portfolio_beta(market_values, symbol_betas)

            cov_matrix: dict[tuple[str, str], float] = {}
            for i, ri in returns_by_symbol.items():
                for j, rj in returns_by_symbol.items():
                    cov_matrix[(i, j)] = covariance(ri, rj) * 252
            pvol = portfolio_volatility(market_values, cov_matrix)

            var_stat = parametric_var(portfolio_value=gross, annualized_vol=pvol, confidence=0.95, horizon_days=1)
            var_result = _to_stat_result_read(var_stat)

            sector_weights: dict[str, float] = {}
            for symbol, mv in market_values.items():
                sector = _sector_of(symbol)
                sector_weights[sector] = sector_weights.get(sector, 0.0) + abs(mv) / gross if gross else 0.0
            neutrality = neutrality_checks(net, gross, pbeta, sector_weights)
        else:
            warnings.append(
                f"fewer than {MIN_RETURN_HISTORY} return observations for one or more held symbols "
                f"or the benchmark ({benchmark_symbol}); beta/volatility/VaR/neutrality not computed"
            )
    else:
        warnings.append("no open positions; exposure/beta/volatility/VaR/neutrality are all trivially zero/undefined")

    equity_series = reconstruct_equity_curve(db, provider, account)
    equity_points: list[RiskEquityPoint] = []
    mdd: float | None = None
    if not equity_series.empty:
        peak = equity_series.iloc[0]
        for ts, value in equity_series.items():
            peak = max(peak, value)
            drawdown = (value - peak) / peak if peak > 0 else 0.0
            equity_points.append(RiskEquityPoint(ts=ts, equity=float(value), drawdown=float(drawdown)))
        mdd = max_drawdown(list(equity_series.to_numpy()))
    else:
        warnings.append("no fills yet; equity curve and drawdown are unavailable")

    return RiskDashboardResponse(
        account_name=account.name,
        as_of=as_of,
        benchmark_symbol=benchmark_symbol,
        gross_exposure=gross,
        net_exposure=net,
        concentration=conc,
        portfolio_beta=pbeta,
        portfolio_volatility=pvol,
        var_95=var_result,
        equity_curve=equity_points,
        max_drawdown=mdd,
        neutrality=neutrality,
        warnings=warnings,
    )
