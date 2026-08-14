"""Anthropic-backed explainer. Minimal stub wired for real use in a later
phase — mirrors `AlpacaProvider`'s pattern exactly. Requires
ANTHROPIC_API_KEY; never hardcode credentials. Not required for the app to
run (`TemplateExplainer` is the default).
"""

from __future__ import annotations

from typing import Any

from app.config import get_settings


class AnthropicExplainer:
    name = "anthropic"

    def __init__(self) -> None:
        settings = get_settings()
        if not settings.anthropic_api_key:
            raise RuntimeError("ANTHROPIC_API_KEY must be set to use AnthropicExplainer")
        self._api_key = settings.anthropic_api_key

    def explain(self, kind: str, data: dict[str, Any]) -> str:
        raise NotImplementedError(
            "AnthropicExplainer.explain is not implemented yet — wire this up when "
            "real LLM-backed explanations are needed. Keep the same structured-data-in, "
            "text-out contract as TemplateExplainer: pass only already-computed results, "
            "never raw bulk market data, and instruct the model to never invent numbers."
        )
