"""Constructors for standard option strategies. Each takes the option
contracts pulled from a chain (`app/services/options_service.get_chain`,
already IV/Greeks-solved) plus the strikes/expirations to use, and returns
a list of `Leg`s priced at each contract's quoted mid — never invented
prices (see CLAUDE.md: never fabricate data). Raises `ValueError` if a
requested contract doesn't exist or has no solvable IV.

No DB/HTTP side effects — pure functions over the caller-supplied contract
list (see ARCHITECTURE.md 3).
"""

from __future__ import annotations

from datetime import date

from app.schemas.options import OptionContractRead
from app.strategies.types import Direction, Leg, OptionLeg, OptionType, StockLeg


def _find(
    contracts: list[OptionContractRead], strike: float, expiration: date, option_type: OptionType
) -> OptionContractRead:
    for c in contracts:
        if c.strike == strike and c.expiration == expiration and c.option_type == option_type:
            if c.implied_volatility is None:
                raise ValueError(
                    f"no solvable IV for {option_type} strike={strike} expiration={expiration} "
                    "(illiquid/near-zero price) — can't build this leg"
                )
            return c
    raise ValueError(f"no {option_type} contract at strike={strike}, expiration={expiration}")


def leg_from_chain(
    contracts: list[OptionContractRead],
    strike: float,
    expiration: date,
    option_type: OptionType,
    direction: Direction,
    quantity: int = 1,
) -> OptionLeg:
    c = _find(contracts, strike, expiration, option_type)
    return OptionLeg(
        option_type=option_type,
        strike=strike,
        expiration=expiration,
        direction=direction,
        entry_price=c.mid,
        entry_iv=c.implied_volatility,
        quantity=quantity,
    )


def vertical_spread(
    contracts: list[OptionContractRead],
    expiration: date,
    long_strike: float,
    short_strike: float,
    option_type: OptionType,
) -> list[Leg]:
    if long_strike == short_strike:
        raise ValueError("long_strike and short_strike must differ")
    return [
        leg_from_chain(contracts, long_strike, expiration, option_type, "long"),
        leg_from_chain(contracts, short_strike, expiration, option_type, "short"),
    ]


def straddle(
    contracts: list[OptionContractRead], expiration: date, strike: float, direction: Direction = "long"
) -> list[Leg]:
    return [
        leg_from_chain(contracts, strike, expiration, "call", direction),
        leg_from_chain(contracts, strike, expiration, "put", direction),
    ]


def strangle(
    contracts: list[OptionContractRead],
    expiration: date,
    call_strike: float,
    put_strike: float,
    direction: Direction = "long",
) -> list[Leg]:
    if call_strike <= put_strike:
        raise ValueError("call_strike must be above put_strike for a strangle")
    return [
        leg_from_chain(contracts, call_strike, expiration, "call", direction),
        leg_from_chain(contracts, put_strike, expiration, "put", direction),
    ]


def butterfly(
    contracts: list[OptionContractRead],
    expiration: date,
    low_strike: float,
    mid_strike: float,
    high_strike: float,
    option_type: OptionType,
) -> list[Leg]:
    if not (low_strike < mid_strike < high_strike):
        raise ValueError("strikes must satisfy low < mid < high")
    return [
        leg_from_chain(contracts, low_strike, expiration, option_type, "long"),
        leg_from_chain(contracts, mid_strike, expiration, option_type, "short", quantity=2),
        leg_from_chain(contracts, high_strike, expiration, option_type, "long"),
    ]


def iron_condor(
    contracts: list[OptionContractRead],
    expiration: date,
    put_long_strike: float,
    put_short_strike: float,
    call_short_strike: float,
    call_long_strike: float,
) -> list[Leg]:
    if not (put_long_strike < put_short_strike < call_short_strike < call_long_strike):
        raise ValueError("strikes must satisfy put_long < put_short < call_short < call_long")
    return [
        leg_from_chain(contracts, put_long_strike, expiration, "put", "long"),
        leg_from_chain(contracts, put_short_strike, expiration, "put", "short"),
        leg_from_chain(contracts, call_short_strike, expiration, "call", "short"),
        leg_from_chain(contracts, call_long_strike, expiration, "call", "long"),
    ]


def collar(
    contracts: list[OptionContractRead],
    expiration: date,
    stock_entry_price: float,
    put_strike: float,
    call_strike: float,
    shares: int = 100,
) -> list[Leg]:
    if put_strike >= call_strike:
        raise ValueError("put_strike must be below call_strike for a collar")
    return [
        StockLeg(direction="long", entry_price=stock_entry_price, quantity=shares),
        leg_from_chain(contracts, put_strike, expiration, "put", "long", quantity=shares // 100),
        leg_from_chain(contracts, call_strike, expiration, "call", "short", quantity=shares // 100),
    ]


def covered_call(
    contracts: list[OptionContractRead],
    expiration: date,
    stock_entry_price: float,
    call_strike: float,
    shares: int = 100,
) -> list[Leg]:
    return [
        StockLeg(direction="long", entry_price=stock_entry_price, quantity=shares),
        leg_from_chain(contracts, call_strike, expiration, "call", "short", quantity=shares // 100),
    ]


def cash_secured_put(contracts: list[OptionContractRead], expiration: date, strike: float) -> list[Leg]:
    return [leg_from_chain(contracts, strike, expiration, "put", "short")]


def calendar_spread(
    contracts: list[OptionContractRead],
    near_expiration: date,
    far_expiration: date,
    strike: float,
    option_type: OptionType,
    direction: Direction = "long",
) -> list[Leg]:
    """Long calendar (direction='long'): sell the near-dated, buy the
    far-dated, same strike — profits from near-term time decay/vol
    collapsing faster than far-term. 'short' reverses both legs.
    """
    if near_expiration >= far_expiration:
        raise ValueError("near_expiration must be before far_expiration")
    near_dir: Direction = "short" if direction == "long" else "long"
    far_dir: Direction = "long" if direction == "long" else "short"
    return [
        leg_from_chain(contracts, strike, near_expiration, option_type, near_dir),
        leg_from_chain(contracts, strike, far_expiration, option_type, far_dir),
    ]


def diagonal_spread(
    contracts: list[OptionContractRead],
    near_expiration: date,
    far_expiration: date,
    near_strike: float,
    far_strike: float,
    option_type: OptionType,
    direction: Direction = "long",
) -> list[Leg]:
    if near_expiration >= far_expiration:
        raise ValueError("near_expiration must be before far_expiration")
    near_dir: Direction = "short" if direction == "long" else "long"
    far_dir: Direction = "long" if direction == "long" else "short"
    return [
        leg_from_chain(contracts, near_strike, near_expiration, option_type, near_dir),
        leg_from_chain(contracts, far_strike, far_expiration, option_type, far_dir),
    ]
