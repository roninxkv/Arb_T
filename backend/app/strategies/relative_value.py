"""Relative-value overlays: delta-neutral hedging, term-structure/skew
trades, dispersion, and a pairs+options expression of a Phase 3 signal
(see PROJECT_SPEC.md 5.7). These are thin, honest constructors — they pick
real contracts from the chain and call `app.strategies.templates` /
`app.strategies.analysis`, they don't add new pricing math. No DB/HTTP
side effects (see ARCHITECTURE.md 3).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.schemas.options import OptionContractRead
from app.strategies import templates
from app.strategies.analysis import DEFAULT_RATE, portfolio_greeks
from app.strategies.types import Leg, OptionType, PortfolioGreeks, StockLeg


def delta_neutral_hedge(
    legs: list[Leg], spot: float, trade_date: date, rate: float = DEFAULT_RATE
) -> StockLeg:
    """The stock position that flattens the portfolio's net delta —
    the standard vol-arb/delta-neutral overlay (long an option structure
    for its vega/gamma, hedge out the directional exposure).
    """
    greeks = portfolio_greeks(legs, spot, trade_date, rate)
    shares_needed = -greeks.delta
    quantity = round(abs(shares_needed))
    if quantity == 0:
        raise ValueError("position is already delta-neutral (within rounding); no hedge needed")
    direction = "long" if shares_needed > 0 else "short"
    return StockLeg(direction=direction, entry_price=spot, quantity=quantity)


def calendar_from_term_structure(
    contracts: list[OptionContractRead],
    near_expiration: date,
    far_expiration: date,
    strike: float,
    option_type: OptionType,
    term_slope: float,
) -> tuple[list[Leg], str]:
    """A long calendar (sell near, buy far) is the standard way to express
    a rich near-dated IV relative to far-dated — i.e. backwardation
    (negative slope). In the normal contango case this is still a valid
    (if less edge-backed) time-decay trade; the note says which is true.
    """
    legs = templates.calendar_spread(contracts, near_expiration, far_expiration, strike, option_type, direction="long")
    if term_slope < 0:
        note = (
            f"term structure is in backwardation (slope={term_slope:.4f}) — near-dated IV is "
            "rich relative to far-dated, which directly supports selling the near leg here."
        )
    else:
        note = (
            f"term structure is in contango (slope={term_slope:.4f}), its normal shape — this "
            "calendar isn't backed by a term-structure richness edge; it's a time-decay/vol bet, "
            "not a relative-value one."
        )
    return legs, note


def risk_reversal_from_skew(
    contracts: list[OptionContractRead],
    expiration: date,
    spot: float,
    skew_slope: float,
    otm_offset_pct: float = 0.05,
) -> tuple[list[Leg], str]:
    """Long risk reversal (long OTM call, short OTM put) — the standard
    trade to fade a steep equity-like (negative in this codebase's sign
    convention — see app.analytics.vol_surface.skew_slope) downside skew:
    sell the rich put, buy the cheaper call.
    """
    calls = sorted((c for c in contracts if c.expiration == expiration and c.option_type == "call"), key=lambda c: c.strike)
    puts = sorted((c for c in contracts if c.expiration == expiration and c.option_type == "put"), key=lambda c: c.strike)
    if not calls or not puts:
        raise ValueError(f"no contracts found for expiration {expiration}")

    call_target = spot * (1 + otm_offset_pct)
    put_target = spot * (1 - otm_offset_pct)
    call_strike = min((c.strike for c in calls if c.strike >= call_target), default=calls[-1].strike)
    put_strike = max((c.strike for c in puts if c.strike <= put_target), default=puts[0].strike)

    legs = [
        templates.leg_from_chain(contracts, call_strike, expiration, "call", "long"),
        templates.leg_from_chain(contracts, put_strike, expiration, "put", "short"),
    ]
    if skew_slope > 0:
        note = (
            f"skew is negative (equity-like, slope={skew_slope:.4f}) — downside puts are "
            "trading rich relative to upside calls, which is exactly what this risk reversal fades."
        )
    else:
        note = (
            f"skew is flat or positive (slope={skew_slope:.4f}) here — there's no downside-richness "
            "edge supporting this trade; it would be a directional bet, not a relative-value one."
        )
    return legs, note


@dataclass(frozen=True)
class DispersionOverlay:
    index_legs: list[Leg]
    component_legs: dict[str, list[Leg]]
    net_cost: float
    greeks: PortfolioGreeks
    warnings: list[str]


def dispersion_overlay(
    index_contracts: list[OptionContractRead],
    index_expiration: date,
    index_strike: float,
    index_spot: float,
    index_trade_date: date,
    components: dict[str, tuple[list[OptionContractRead], date, float, float, float]],
    rate: float = DEFAULT_RATE,
) -> DispersionOverlay:
    """Short the index straddle, long a weighted basket of single-name
    straddles — the classic dispersion trade (long correlation risk is
    replaced with long single-name vol, short index vol).

    `components` maps symbol -> (contracts, expiration, strike, spot, weight).
    Each underlying's Greeks are computed independently and summed for a
    portfolio-level dollar-Greeks view; this does NOT produce a single
    combined payoff curve, since that would require assuming a joint price
    path across multiple independent underlyings — out of scope here.
    """
    from app.strategies.templates import straddle

    index_legs = straddle(index_contracts, index_expiration, index_strike, direction="short")
    index_greeks = portfolio_greeks(index_legs, index_spot, index_trade_date, rate)
    total_cost = sum(leg.entry_price * (100 * leg.quantity) * (1 if leg.direction == "long" else -1) for leg in index_legs)

    agg = {"delta": index_greeks.delta, "gamma": index_greeks.gamma, "theta": index_greeks.theta, "vega": index_greeks.vega, "rho": index_greeks.rho}
    component_legs: dict[str, list[Leg]] = {}
    warnings: list[str] = []

    for symbol, (contracts, expiration, strike, spot, weight) in components.items():
        try:
            legs = straddle(contracts, expiration, strike, direction="long")
        except ValueError as exc:
            warnings.append(f"{symbol}: {exc}")
            continue
        scaled_legs = [
            type(leg)(**{**leg.__dict__, "quantity": max(1, round(leg.quantity * weight))}) for leg in legs
        ]
        component_legs[symbol] = scaled_legs
        g = portfolio_greeks(scaled_legs, spot, index_trade_date, rate)
        agg["delta"] += g.delta
        agg["gamma"] += g.gamma
        agg["theta"] += g.theta
        agg["vega"] += g.vega
        agg["rho"] += g.rho
        total_cost += sum(
            leg.entry_price * (100 * leg.quantity) * (1 if leg.direction == "long" else -1) for leg in scaled_legs
        )

    return DispersionOverlay(
        index_legs=index_legs,
        component_legs=component_legs,
        net_cost=total_cost,
        greeks=PortfolioGreeks(**agg),
        warnings=warnings,
    )


def pairs_options_overlay(
    outperform_contracts: list[OptionContractRead],
    underperform_contracts: list[OptionContractRead],
    expiration: date,
    outperform_strike: float,
    underperform_strike: float,
) -> dict[str, list[Leg]]:
    """A simple options expression of a Phase 3 pairs signal: long a call
    on the symbol expected to outperform, long a put on the symbol
    expected to underperform. Directional, not delta-hedged — a cheap way
    to express a statistical-arbitrage view with defined risk (unlike
    shorting the underperformer outright), not a market-neutral structure.
    """
    return {
        "outperform": [templates.leg_from_chain(outperform_contracts, outperform_strike, expiration, "call", "long")],
        "underperform": [templates.leg_from_chain(underperform_contracts, underperform_strike, expiration, "put", "long")],
    }
