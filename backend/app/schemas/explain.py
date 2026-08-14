from typing import Any, Literal

from pydantic import BaseModel

ExplainKind = Literal[
    "signal", "stat_test", "pair_breakdown", "options_structure", "news_summary", "overlooked_risks"
]


class ExplainRequest(BaseModel):
    kind: ExplainKind
    data: dict[str, Any]


class ExplainResponse(BaseModel):
    kind: str
    text: str
    source: str
