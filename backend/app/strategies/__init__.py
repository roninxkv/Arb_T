"""Derivative strategy builder: leg types, payoff/Greeks/breakeven
analysis, standard strategy templates, and relative-value overlays.
Populated starting Phase 5 (see ARCHITECTURE.md 1).
"""

from app.strategies.analysis import analyze_strategy, net_cost, nearest_expiration, portfolio_greeks
from app.strategies.types import (
    Leg,
    OptionLeg,
    PayoffPoint,
    PortfolioGreeks,
    StockLeg,
    StrategyAnalysis,
)

__all__ = [
    "analyze_strategy",
    "net_cost",
    "nearest_expiration",
    "portfolio_greeks",
    "Leg",
    "OptionLeg",
    "StockLeg",
    "PayoffPoint",
    "PortfolioGreeks",
    "StrategyAnalysis",
]
