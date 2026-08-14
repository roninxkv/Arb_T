"""AI explanation layer abstraction. Nothing outside this package should
call an LLM SDK directly — everything goes through `Explainer`, mirroring
the market-data provider pattern (ARCHITECTURE.md 3).
"""

from __future__ import annotations

from typing import Any, Protocol


class Explainer(Protocol):
    """Structured-data-in, text-out only. Implementations must never
    invent prices, statistics, or facts not present in `data` — unavailable
    fields are described as unavailable, not guessed (see CLAUDE.md and
    PROJECT_SPEC.md 5.12).
    """

    name: str

    def explain(self, kind: str, data: dict[str, Any]) -> str: ...
