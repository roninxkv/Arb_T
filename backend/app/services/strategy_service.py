"""Builds a named strategy template from a live option chain and runs it
through the pure strategy analysis engine. Route handlers stay thin — this
is the "fetch then compute" glue (ARCHITECTURE.md 3).
"""

from __future__ import annotations

from datetime import date

from app.providers.base import MarketDataProvider
from app.schemas.options import OptionContractRead
from app.schemas.strategy import (
    LegRead,
    PayoffPointRead,
    PortfolioGreeksRead,
    StrategyAnalysisResponse,
    StrategyBuildRequest,
    StrategyCatalogEntry,
)
from app.services.options_service import get_chain
from app.strategies import templates
from app.strategies.analysis import analyze_strategy
from app.strategies.types import Leg, StockLeg, StrategyAnalysis

STRATEGY_TYPES: dict[str, str] = {
    "vertical_spread": "relative_value",
    "straddle": "volatility_speculation",
    "strangle": "volatility_speculation",
    "butterfly": "volatility_speculation",
    "iron_condor": "volatility_speculation",
    "collar": "hedging",
    "covered_call": "hedging",
    "cash_secured_put": "directional_speculation",
    "calendar_spread": "relative_value",
    "diagonal_spread": "relative_value",
}

CATALOG: list[StrategyCatalogEntry] = [
    StrategyCatalogEntry(
        name="vertical_spread", strategy_type="relative_value",
        required_strikes=["long_strike", "short_strike"], needs_option_type=True,
        needs_direction=False, needs_stock_entry_price=False, needs_two_expirations=False,
        description="Buy one strike, sell another, same expiration and option type.",
    ),
    StrategyCatalogEntry(
        name="straddle", strategy_type="volatility_speculation",
        required_strikes=["strike"], needs_option_type=False,
        needs_direction=True, needs_stock_entry_price=False, needs_two_expirations=False,
        description="Call + put at the same strike — a pure bet on volatility.",
    ),
    StrategyCatalogEntry(
        name="strangle", strategy_type="volatility_speculation",
        required_strikes=["call_strike", "put_strike"], needs_option_type=False,
        needs_direction=True, needs_stock_entry_price=False, needs_two_expirations=False,
        description="OTM call + OTM put — a cheaper, wider bet on volatility.",
    ),
    StrategyCatalogEntry(
        name="butterfly", strategy_type="volatility_speculation",
        required_strikes=["low_strike", "mid_strike", "high_strike"], needs_option_type=True,
        needs_direction=False, needs_stock_entry_price=False, needs_two_expirations=False,
        description="Long low + high strikes, short 2x the middle strike — bets the underlying pins near the middle.",
    ),
    StrategyCatalogEntry(
        name="iron_condor", strategy_type="volatility_speculation",
        required_strikes=["put_long_strike", "put_short_strike", "call_short_strike", "call_long_strike"],
        needs_option_type=False, needs_direction=False, needs_stock_entry_price=False,
        needs_two_expirations=False,
        description="Short put spread + short call spread — defined-risk bet the underlying stays in a range.",
    ),
    StrategyCatalogEntry(
        name="collar", strategy_type="hedging",
        required_strikes=["put_strike", "call_strike"], needs_option_type=False,
        needs_direction=False, needs_stock_entry_price=True, needs_two_expirations=False,
        description="Long stock + protective put, financed by a short call — caps both loss and upside.",
    ),
    StrategyCatalogEntry(
        name="covered_call", strategy_type="hedging",
        required_strikes=["call_strike"], needs_option_type=False,
        needs_direction=False, needs_stock_entry_price=True, needs_two_expirations=False,
        description="Long stock + short call — collects premium, caps upside.",
    ),
    StrategyCatalogEntry(
        name="cash_secured_put", strategy_type="directional_speculation",
        required_strikes=["strike"], needs_option_type=False,
        needs_direction=False, needs_stock_entry_price=False, needs_two_expirations=False,
        description="Short a put with cash reserved to buy the stock if assigned.",
    ),
    StrategyCatalogEntry(
        name="calendar_spread", strategy_type="relative_value",
        required_strikes=["strike"], needs_option_type=True,
        needs_direction=True, needs_stock_entry_price=False, needs_two_expirations=True,
        description="Sell near-dated, buy far-dated at the same strike — a time-decay/term-structure trade.",
    ),
    StrategyCatalogEntry(
        name="diagonal_spread", strategy_type="relative_value",
        required_strikes=["near_strike", "far_strike"], needs_option_type=True,
        needs_direction=True, needs_stock_entry_price=False, needs_two_expirations=True,
        description="Like a calendar, but the near and far legs use different strikes.",
    ),
]


def _strike(strikes: dict[str, float], name: str) -> float:
    if name not in strikes:
        raise ValueError(f"strikes must include {name!r} for this strategy")
    return strikes[name]


def _require(value, name: str):
    if value is None:
        raise ValueError(f"{name} is required for this strategy")
    return value


def _build_legs(req: StrategyBuildRequest, contracts: list[OptionContractRead], spot: float) -> list[Leg]:
    s = req.strikes
    if req.strategy == "vertical_spread":
        return templates.vertical_spread(
            contracts, _require(req.expiration, "expiration"), _strike(s, "long_strike"),
            _strike(s, "short_strike"), _require(req.option_type, "option_type"),
        )
    if req.strategy == "straddle":
        return templates.straddle(contracts, _require(req.expiration, "expiration"), _strike(s, "strike"), req.direction)
    if req.strategy == "strangle":
        return templates.strangle(
            contracts, _require(req.expiration, "expiration"), _strike(s, "call_strike"),
            _strike(s, "put_strike"), req.direction,
        )
    if req.strategy == "butterfly":
        return templates.butterfly(
            contracts, _require(req.expiration, "expiration"), _strike(s, "low_strike"),
            _strike(s, "mid_strike"), _strike(s, "high_strike"), _require(req.option_type, "option_type"),
        )
    if req.strategy == "iron_condor":
        return templates.iron_condor(
            contracts, _require(req.expiration, "expiration"), _strike(s, "put_long_strike"),
            _strike(s, "put_short_strike"), _strike(s, "call_short_strike"), _strike(s, "call_long_strike"),
        )
    if req.strategy == "collar":
        return templates.collar(
            contracts, _require(req.expiration, "expiration"), req.stock_entry_price or spot,
            _strike(s, "put_strike"), _strike(s, "call_strike"), req.shares,
        )
    if req.strategy == "covered_call":
        return templates.covered_call(
            contracts, _require(req.expiration, "expiration"), req.stock_entry_price or spot,
            _strike(s, "call_strike"), req.shares,
        )
    if req.strategy == "cash_secured_put":
        return templates.cash_secured_put(contracts, _require(req.expiration, "expiration"), _strike(s, "strike"))
    if req.strategy == "calendar_spread":
        return templates.calendar_spread(
            contracts, _require(req.near_expiration, "near_expiration"), _require(req.far_expiration, "far_expiration"),
            _strike(s, "strike"), _require(req.option_type, "option_type"), req.direction,
        )
    if req.strategy == "diagonal_spread":
        return templates.diagonal_spread(
            contracts, _require(req.near_expiration, "near_expiration"), _require(req.far_expiration, "far_expiration"),
            _strike(s, "near_strike"), _strike(s, "far_strike"), _require(req.option_type, "option_type"), req.direction,
        )
    raise ValueError(f"unknown strategy {req.strategy!r}")


def _leg_read(leg: Leg) -> LegRead:
    if isinstance(leg, StockLeg):
        return LegRead(kind="stock", direction=leg.direction, entry_price=leg.entry_price, quantity=leg.quantity)
    return LegRead(
        kind="option",
        option_type=leg.option_type,
        strike=leg.strike,
        expiration=leg.expiration,
        direction=leg.direction,
        entry_price=leg.entry_price,
        quantity=leg.quantity,
        entry_iv=leg.entry_iv,
    )


def build_strategy(provider: MarketDataProvider, req: StrategyBuildRequest) -> StrategyAnalysisResponse:
    symbol = req.symbol.strip().upper()
    as_of = req.as_of or date.today()
    chain = get_chain(provider, symbol, as_of=as_of)

    legs = _build_legs(req, chain.contracts, chain.spot)
    analysis: StrategyAnalysis = analyze_strategy(
        legs, spot=chain.spot, trade_date=as_of, strategy_type=STRATEGY_TYPES.get(req.strategy)
    )

    return StrategyAnalysisResponse(
        symbol=symbol,
        strategy=req.strategy,
        strategy_type=analysis.strategy_type,
        spot=chain.spot,
        trade_date=as_of,
        legs=[_leg_read(leg) for leg in legs],
        net_cost=analysis.net_cost,
        max_profit=analysis.max_profit,
        max_loss=analysis.max_loss,
        breakevens=analysis.breakevens,
        greeks=PortfolioGreeksRead(**analysis.greeks.__dict__),
        payoff_at_expiration=[PayoffPointRead(spot=p.spot, pnl=p.pnl) for p in analysis.payoff_at_expiration],
        expiration_view=analysis.expiration_view,
        warnings=analysis.warnings,
        assumptions=analysis.assumptions,
    )
