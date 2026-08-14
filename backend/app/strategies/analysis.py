"""Pure strategy analysis: net cost, portfolio Greeks, payoff-at-expiration
diagram, max profit/loss, and breakevens for an arbitrary combination of
option and stock legs. No DB/HTTP side effects (see ARCHITECTURE.md 3).
"""

from __future__ import annotations

from datetime import date

from app.analytics.options import bs_greeks, bs_price, intrinsic_value
from app.strategies.types import (
    Leg,
    OptionLeg,
    PayoffPoint,
    PortfolioGreeks,
    StockLeg,
    StrategyAnalysis,
    StrategyType,
)

DEFAULT_RATE = 0.04
N_SCAN_POINTS = 400


def _sign(leg: Leg) -> float:
    return 1.0 if leg.direction == "long" else -1.0


def _multiplier(leg: Leg) -> float:
    return 100.0 * leg.quantity if isinstance(leg, OptionLeg) else float(leg.quantity)


def leg_value_per_share(leg: Leg, spot: float, as_of: date, rate: float = DEFAULT_RATE) -> float:
    if isinstance(leg, StockLeg):
        return spot
    if as_of >= leg.expiration or spot <= 0:
        # spot=0 is Black-Scholes' degenerate case (undefined d1/d2), but it's
        # also the economic limit BS price converges to: intrinsic value.
        return intrinsic_value(spot, leg.strike, leg.option_type)
    years = (leg.expiration - as_of).days / 365
    if leg.entry_iv is None or years <= 0:
        raise ValueError(
            f"cannot reprice a live option leg (strike={leg.strike}, "
            f"expiration={leg.expiration}) as of {as_of} without entry_iv"
        )
    return bs_price(spot, leg.strike, years, rate, leg.entry_iv, leg.option_type)


def leg_pnl_per_share(leg: Leg, spot: float, as_of: date, rate: float = DEFAULT_RATE) -> float:
    value = leg_value_per_share(leg, spot, as_of, rate)
    return (value - leg.entry_price) * _sign(leg)


def strategy_pnl(legs: list[Leg], spot: float, as_of: date, rate: float = DEFAULT_RATE) -> float:
    return sum(leg_pnl_per_share(leg, spot, as_of, rate) * _multiplier(leg) for leg in legs)


def net_cost(legs: list[Leg]) -> float:
    return sum(leg.entry_price * _multiplier(leg) * _sign(leg) for leg in legs)


def nearest_expiration(legs: list[Leg]) -> date | None:
    expirations = [leg.expiration for leg in legs if isinstance(leg, OptionLeg)]
    return min(expirations) if expirations else None


def _upside_slope(legs: list[Leg]) -> float:
    """Net $ P&L per $1 move in spot, evaluated far beyond every strike
    (where intrinsic value is exactly linear) — determines whether profit
    or loss is unbounded to the upside. There is no equivalent downside
    check: spot has a hard floor at 0, so the downside is always bounded.
    """
    slope = 0.0
    for leg in legs:
        if isinstance(leg, StockLeg):
            slope += leg.quantity * _sign(leg)
        elif leg.option_type == "call":
            slope += 100 * leg.quantity * _sign(leg)
        # deep OTM puts beyond all strikes contribute 0 slope
    return slope


def portfolio_greeks(
    legs: list[Leg], spot: float, as_of: date, rate: float = DEFAULT_RATE
) -> PortfolioGreeks:
    delta = gamma = theta = vega = rho = 0.0
    for leg in legs:
        sign = _sign(leg)
        mult = _multiplier(leg)
        if isinstance(leg, StockLeg):
            delta += sign * mult
            continue
        if as_of >= leg.expiration:
            continue  # expired legs contribute no live Greeks
        years = (leg.expiration - as_of).days / 365
        if leg.entry_iv is None or years <= 0:
            raise ValueError(
                f"cannot compute Greeks for a live option leg (strike={leg.strike}, "
                f"expiration={leg.expiration}) without entry_iv"
            )
        g = bs_greeks(spot, leg.strike, years, rate, leg.entry_iv, leg.option_type)
        delta += sign * mult * g.delta
        gamma += sign * mult * g.gamma
        theta += sign * mult * g.theta
        vega += sign * mult * g.vega
        rho += sign * mult * g.rho
    return PortfolioGreeks(delta=delta, gamma=gamma, theta=theta, vega=vega, rho=rho)


def analyze_strategy(
    legs: list[Leg],
    spot: float,
    trade_date: date,
    rate: float = DEFAULT_RATE,
    expiration_view: date | None = None,
    strategy_type: StrategyType | None = None,
) -> StrategyAnalysis:
    if not legs:
        raise ValueError("strategy must have at least one leg")

    expiration_view = expiration_view or nearest_expiration(legs) or trade_date

    strikes = [leg.strike for leg in legs if isinstance(leg, OptionLeg)]
    stock_prices = [leg.entry_price for leg in legs if isinstance(leg, StockLeg)]
    reference_prices = strikes + stock_prices + [spot]
    lo = max(0.0, min(reference_prices) * 0.5)
    hi = max(reference_prices) * 3.0
    step = (hi - lo) / (N_SCAN_POINTS - 1) if hi > lo else 1.0
    spot_range = sorted({lo + i * step for i in range(N_SCAN_POINTS)} | set(strikes) | {0.0})
    spot_range = [s for s in spot_range if lo <= s <= hi or s == 0.0]

    pnls = [strategy_pnl(legs, s, expiration_view, rate) for s in spot_range]
    payoff = [PayoffPoint(spot=s, pnl=p) for s, p in zip(spot_range, pnls)]

    upside_slope = _upside_slope(legs)
    raw_max = max(pnls)
    raw_min = min(pnls)
    max_profit = None if upside_slope > 1e-9 else raw_max
    max_loss = None if upside_slope < -1e-9 else raw_min

    breakevens: list[float] = []
    for i in range(len(spot_range) - 1):
        y0, y1 = pnls[i], pnls[i + 1]
        if abs(y0) < 1e-9:
            breakevens.append(spot_range[i])
        elif y0 * y1 < 0:
            x0, x1 = spot_range[i], spot_range[i + 1]
            frac = -y0 / (y1 - y0)
            breakevens.append(x0 + frac * (x1 - x0))
    deduped: list[float] = []
    for b in breakevens:
        if not deduped or abs(b - deduped[-1]) > max(hi, 1.0) * 1e-4:
            deduped.append(round(b, 4))

    warnings: list[str] = []
    if upside_slope != 0:
        warnings.append(
            "this strategy has unbounded profit or loss potential to the upside; the "
            "reported extremum only reflects the finite scan range"
        )

    greeks = portfolio_greeks(legs, spot, trade_date, rate)

    return StrategyAnalysis(
        net_cost=net_cost(legs),
        max_profit=max_profit,
        max_loss=max_loss,
        breakevens=deduped,
        greeks=greeks,
        payoff_at_expiration=payoff,
        expiration_view=expiration_view,
        strategy_type=strategy_type,
        warnings=warnings,
    )
