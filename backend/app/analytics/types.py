"""Shared result shape for analytics functions that produce a statistical
test or estimate (as opposed to a plain transform like a moving average).

Every statistical *test* returned to the frontend carries its own
interpretation, supporting statistics, significance info, warnings, and
assumptions rather than a bare number — see PROJECT_SPEC.md 5.2.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class StatResult:
    result: Any
    interpretation: str
    statistics: dict[str, float]
    significance: dict[str, Any]
    warnings: list[str] = field(default_factory=list)
    assumptions: list[str] = field(default_factory=list)
