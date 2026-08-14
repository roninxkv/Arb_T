"""Static universe definitions for scanning. Illustrative sector groupings
over the symbols the configured provider actually knows about — not real
index-constituent data (that would require a data feed this project
doesn't have yet; see PROJECT_SPEC.md 5.1 on never fabricating data).
"""

from __future__ import annotations

DEFAULT_SECTORS: dict[str, list[str]] = {
    "mega_cap_tech": ["AAPL", "MSFT", "GOOGL"],
    "broad_market": ["SPY", "QQQ"],
    "consumer_staples": ["KO", "PEP"],
    "energy": ["XOM", "CVX"],
}


def default_universe() -> list[str]:
    symbols: set[str] = set()
    for group in DEFAULT_SECTORS.values():
        symbols.update(group)
    return sorted(symbols)
