"""Black-Scholes option pricing, Greeks, and implied volatility. Pure
functions — no DB/HTTP side effects (see ARCHITECTURE.md 3).

European options, continuous compounding, no dividend yield. That's a
simplification worth stating up front (see PROJECT_SPEC.md 5.5): this is
adequate for research/education use but a real options desk would need
dividend yield and American-exercise adjustments.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal

from scipy.stats import norm

OptionType = Literal["call", "put"]


@dataclass(frozen=True)
class Greeks:
    delta: float
    gamma: float
    theta: float  # per calendar day
    vega: float  # per 1 vol point (0.01)
    rho: float  # per 1% rate move (0.01)


def _d1_d2(spot: float, strike: float, time_to_expiry: float, rate: float, vol: float) -> tuple[float, float]:
    if spot <= 0 or strike <= 0:
        raise ValueError("spot and strike must be positive")
    if time_to_expiry <= 0:
        raise ValueError("time_to_expiry must be positive")
    if vol <= 0:
        raise ValueError("vol must be positive")
    d1 = (math.log(spot / strike) + (rate + 0.5 * vol**2) * time_to_expiry) / (
        vol * math.sqrt(time_to_expiry)
    )
    d2 = d1 - vol * math.sqrt(time_to_expiry)
    return d1, d2


def bs_price(
    spot: float,
    strike: float,
    time_to_expiry: float,
    rate: float,
    vol: float,
    option_type: OptionType,
) -> float:
    d1, d2 = _d1_d2(spot, strike, time_to_expiry, rate, vol)
    disc = math.exp(-rate * time_to_expiry)
    if option_type == "call":
        return spot * norm.cdf(d1) - strike * disc * norm.cdf(d2)
    return strike * disc * norm.cdf(-d2) - spot * norm.cdf(-d1)


def bs_greeks(
    spot: float,
    strike: float,
    time_to_expiry: float,
    rate: float,
    vol: float,
    option_type: OptionType,
) -> Greeks:
    d1, d2 = _d1_d2(spot, strike, time_to_expiry, rate, vol)
    disc = math.exp(-rate * time_to_expiry)
    pdf_d1 = norm.pdf(d1)
    sqrt_t = math.sqrt(time_to_expiry)

    gamma = pdf_d1 / (spot * vol * sqrt_t)
    vega = spot * pdf_d1 * sqrt_t / 100

    if option_type == "call":
        delta = norm.cdf(d1)
        theta_annual = (
            -spot * pdf_d1 * vol / (2 * sqrt_t) - rate * strike * disc * norm.cdf(d2)
        )
        rho = strike * time_to_expiry * disc * norm.cdf(d2) / 100
    else:
        delta = norm.cdf(d1) - 1
        theta_annual = (
            -spot * pdf_d1 * vol / (2 * sqrt_t) + rate * strike * disc * norm.cdf(-d2)
        )
        rho = -strike * time_to_expiry * disc * norm.cdf(-d2) / 100

    return Greeks(
        delta=float(delta),
        gamma=float(gamma),
        theta=float(theta_annual / 365),
        vega=float(vega),
        rho=float(rho),
    )


def implied_volatility(
    price: float,
    spot: float,
    strike: float,
    time_to_expiry: float,
    rate: float,
    option_type: OptionType,
    initial_guess: float = 0.3,
    tol: float = 1e-6,
    max_iterations: int = 100,
) -> float:
    """Solve for the volatility that reprices `price` under Black-Scholes,
    via Newton-Raphson (falling back to bisection if Newton stalls).
    """
    intrinsic = intrinsic_value(spot, strike, option_type)
    if price < intrinsic - 1e-9:
        raise ValueError("price is below intrinsic value; no volatility solves this (arbitrage)")

    vol = initial_guess
    for _ in range(max_iterations):
        vol = max(vol, 1e-6)
        try:
            model_price = bs_price(spot, strike, time_to_expiry, rate, vol, option_type)
            greeks = bs_greeks(spot, strike, time_to_expiry, rate, vol, option_type)
        except ValueError:
            break
        vega_per_unit_vol = greeks.vega * 100
        diff = model_price - price
        if abs(diff) < tol:
            return vol
        if vega_per_unit_vol < 1e-8:
            break
        vol -= diff / vega_per_unit_vol

    # Newton didn't converge (or vega collapsed) — bisection is slower but robust.
    lo, hi = 1e-4, 5.0
    for _ in range(200):
        mid = (lo + hi) / 2
        model_price = bs_price(spot, strike, time_to_expiry, rate, mid, option_type)
        if abs(model_price - price) < tol:
            return mid
        if model_price > price:
            hi = mid
        else:
            lo = mid
    raise ValueError("implied volatility did not converge")


def moneyness(spot: float, strike: float) -> float:
    """log-moneyness: ln(spot / strike). 0 = at the money, >0 = spot above
    strike (ITM for a call), <0 = spot below strike (OTM for a call).
    """
    if spot <= 0 or strike <= 0:
        raise ValueError("spot and strike must be positive")
    return math.log(spot / strike)


def intrinsic_value(spot: float, strike: float, option_type: OptionType) -> float:
    if option_type == "call":
        return max(0.0, spot - strike)
    return max(0.0, strike - spot)


def extrinsic_value(price: float, spot: float, strike: float, option_type: OptionType) -> float:
    return price - intrinsic_value(spot, strike, option_type)


def breakeven(strike: float, price: float, option_type: OptionType) -> float:
    if option_type == "call":
        return strike + price
    return strike - price
