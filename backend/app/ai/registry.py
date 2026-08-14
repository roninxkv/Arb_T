from functools import lru_cache

from app.ai.base import Explainer
from app.ai.template_explainer import TemplateExplainer
from app.config import get_settings


@lru_cache
def get_explainer() -> Explainer:
    settings = get_settings()
    name = settings.ai_explainer.lower()

    if name == "template":
        return TemplateExplainer()

    if name == "anthropic":
        from app.ai.anthropic_explainer import AnthropicExplainer

        return AnthropicExplainer()

    raise ValueError(f"Unknown AI_EXPLAINER: {name!r}")
