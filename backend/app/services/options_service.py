"""Fetches an option chain through the provider abstraction and enriches
each contract with implied volatility + Greeks via `app/analytics`. Route
handlers stay thin — this is the "fetch then compute" glue (ARCHITECTURE.md
3). Every IV/Greeks figure is derived by solving Black-Scholes against the
contract's own quoted mid price — never invented for illiquid strikes
where the solve fails (see CLAUDE.md: never fabricate data).
"""

from __future__ import annotations

from datetime import date, timedelta

from app.analytics.options import bs_greeks, breakeven, extrinsic_value, implied_volatility, intrinsic_value, moneyness
from app.providers.base import MarketDataProvider
from app.schemas.options import OptionChainResponse, OptionContractRead

DEFAULT_RATE = 0.04


def get_spot_price(provider: MarketDataProvider, symbol: str, as_of: date) -> float:
    bars = provider.get_historical_bars(symbol, as_of - timedelta(days=10), as_of)
    if not bars:
        raise ValueError(f"No price data for {symbol!r} as of {as_of}")
    return bars[-1].close


def get_chain(
    provider: MarketDataProvider,
    symbol: str,
    as_of: date | None = None,
    expiration: date | None = None,
    rate: float = DEFAULT_RATE,
) -> OptionChainResponse:
    symbol = symbol.strip().upper()
    as_of = as_of or date.today()
    spot = get_spot_price(provider, symbol, as_of)

    raw_chain = provider.get_option_chain(
        symbol, as_of=as_of, expirations=[expiration] if expiration else None
    )
    if not raw_chain:
        raise ValueError(f"No option chain available for {symbol!r} as of {as_of}")

    contracts: list[OptionContractRead] = []
    unsolved = 0
    for c in raw_chain:
        days_to_expiry = (c.expiration - as_of).days
        years = max(days_to_expiry, 1) / 365
        mid = round((c.bid + c.ask) / 2, 4)

        iv: float | None = None
        greeks = None
        try:
            iv = implied_volatility(mid, spot, c.strike, years, rate, c.option_type)
            greeks = bs_greeks(spot, c.strike, years, rate, iv, c.option_type)
        except ValueError:
            unsolved += 1

        contracts.append(
            OptionContractRead(
                symbol=c.symbol,
                expiration=c.expiration,
                strike=c.strike,
                option_type=c.option_type,
                bid=c.bid,
                ask=c.ask,
                mid=mid,
                last=c.last,
                volume=c.volume,
                open_interest=c.open_interest,
                implied_volatility=iv,
                delta=greeks.delta if greeks else None,
                gamma=greeks.gamma if greeks else None,
                theta=greeks.theta if greeks else None,
                vega=greeks.vega if greeks else None,
                rho=greeks.rho if greeks else None,
                moneyness=moneyness(spot, c.strike),
                intrinsic_value=intrinsic_value(spot, c.strike, c.option_type),
                extrinsic_value=extrinsic_value(mid, spot, c.strike, c.option_type) if iv is not None else None,
                breakeven=breakeven(c.strike, mid, c.option_type),
                days_to_expiry=days_to_expiry,
            )
        )

    warnings: list[str] = []
    if unsolved:
        warnings.append(
            f"implied volatility could not be solved for {unsolved} contract(s) "
            "(price at or below intrinsic value) — shown as unavailable"
        )

    return OptionChainResponse(
        symbol=symbol,
        as_of=as_of,
        spot=spot,
        risk_free_rate=rate,
        expirations=sorted({c.expiration for c in raw_chain}),
        contracts=contracts,
        warnings=warnings,
    )
