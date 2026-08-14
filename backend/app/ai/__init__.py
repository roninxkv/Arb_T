"""Isolated AI explanation layer: structured-data-in, text-out only, never
invents numbers (see PROJECT_SPEC.md 5.12). `TemplateExplainer` is the
default, requiring no API key — the same mock/real split as
`app/providers/`. Populated starting Phase 6.
"""

from app.ai.base import Explainer
from app.ai.registry import get_explainer
from app.ai.template_explainer import TemplateExplainer

__all__ = ["Explainer", "get_explainer", "TemplateExplainer"]
