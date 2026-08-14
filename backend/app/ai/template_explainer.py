"""Deterministic, rule-based explanations. The default `Explainer` — no API
key required, mirroring `MockProvider` for market data. Every sentence it
produces is built from fields already present in the input `data`; it
never computes a new number and never invents one (see CLAUDE.md: never
fabricate data; PROJECT_SPEC.md 5.12: never invent prices or statistics).
"""

from __future__ import annotations

from typing import Any


def _num(x: Any, digits: int = 4) -> str:
    return f"{x:.{digits}f}" if isinstance(x, (int, float)) else "not available"


def _pct(x: Any, digits: int = 1) -> str:
    return f"{x * 100:.{digits}f}%" if isinstance(x, (int, float)) else "not available"


def _warnings_and_assumptions(data: dict[str, Any]) -> str:
    parts: list[str] = []
    warnings = data.get("warnings")
    if isinstance(warnings, list) and warnings:
        parts.append("Warnings: " + "; ".join(str(w) for w in warnings) + ".")
    assumptions = data.get("assumptions")
    if isinstance(assumptions, list) and assumptions:
        parts.append("Assumptions: " + "; ".join(str(a) for a in assumptions) + ".")
    return " ".join(parts)


def explain_signal(data: dict[str, Any]) -> str:
    symbol_a, symbol_b = data.get("symbol_a", "?"), data.get("symbol_b", "?")
    status = data.get("status", "unknown")
    signal_type = data.get("signal_type")
    strength = data.get("signal_strength")
    confidence = data.get("confidence")
    zscore = (data.get("current_values") or {}).get("zscore")
    entry_condition, exit_condition = data.get("entry_condition"), data.get("exit_condition")
    risk_factors = data.get("risk_factors") or []

    sentences = [
        f"The {symbol_a}/{symbol_b} pairs signal is currently '{status}'"
        + (f" ({signal_type})." if signal_type else ".")
    ]
    if zscore is not None:
        sentences.append(f"The spread's current z-score is {_num(zscore, 2)}.")
    if strength is not None:
        sentences.append(f"Signal strength (|z-score|) is {_num(strength, 2)}.")
    if confidence is not None:
        sentences.append(f"Confidence (1 - cointegration p-value) is {_pct(confidence, 0)}.")
    if entry_condition or exit_condition:
        sentences.append(
            f"Entry condition: {entry_condition or 'not set'}; exit condition: {exit_condition or 'not set'}."
        )
    if risk_factors:
        sentences.append("Flagged risk factors: " + "; ".join(str(r) for r in risk_factors) + ".")
    extra = _warnings_and_assumptions(data)
    if extra:
        sentences.append(extra)
    return " ".join(sentences)


def explain_stat_test(data: dict[str, Any]) -> str:
    """Generic over any `StatResult`-shaped dict — cointegration, ADF,
    half-life, regression, term structure, skew, regime, dispersion all
    share this shape (result/interpretation/statistics/significance/
    warnings/assumptions) since Phase 2.
    """
    interpretation = data.get("interpretation")
    if not interpretation:
        return "No interpretation was provided for this statistical result."
    sentences = [interpretation]
    stats = data.get("statistics") or {}
    if stats:
        stat_strs = [f"{k}={v:.4f}" if isinstance(v, (int, float)) else f"{k}={v}" for k, v in stats.items()]
        sentences.append("Supporting statistics: " + ", ".join(stat_strs) + ".")
    significance = data.get("significance") or {}
    if "p_value" in significance:
        sentences.append(f"p-value {_num(significance['p_value'])} at alpha={significance.get('alpha', 0.05)}.")
    extra = _warnings_and_assumptions(data)
    if extra:
        sentences.append(extra)
    return " ".join(sentences)


def explain_pair_breakdown(data: dict[str, Any]) -> str:
    symbol_a, symbol_b = data.get("symbol_a", "?"), data.get("symbol_b", "?")
    sentences = [f"Pair breakdown for {symbol_a}/{symbol_b}."]
    if data.get("correlation") is not None:
        sentences.append(f"Full-sample correlation is {_num(data['correlation'], 3)}.")
    if data.get("hedge_ratio") is not None:
        sentences.append(f"Hedge ratio ({symbol_a} per unit {symbol_b}) is {_num(data['hedge_ratio'])}.")
    for key in ("cointegration", "adf_on_spread", "half_life"):
        sub = data.get(key)
        if isinstance(sub, dict) and sub.get("interpretation"):
            sentences.append(sub["interpretation"])
    extra = _warnings_and_assumptions(data)
    if extra:
        sentences.append(extra)
    return " ".join(sentences)


def explain_options_structure(data: dict[str, Any]) -> str:
    strategy = data.get("strategy", "strategy").replace("_", " ")
    strategy_type = data.get("strategy_type")
    net_cost, max_profit, max_loss = data.get("net_cost"), data.get("max_profit"), data.get("max_loss")
    breakevens = data.get("breakevens") or []
    greeks = data.get("greeks") or {}

    sentences = [f"This is a {strategy}" + (f" ({strategy_type.replace('_', ' ')})." if strategy_type else ".")]
    if isinstance(net_cost, (int, float)):
        sentences.append(f"Net {'debit' if net_cost >= 0 else 'credit'} of ${abs(net_cost):.2f}.")
    sentences.append(f"Max profit: {'unbounded' if max_profit is None else f'${max_profit:.2f}'}.")
    sentences.append(f"Max loss: {'unbounded' if max_loss is None else f'${max_loss:.2f}'}.")
    if breakevens:
        sentences.append("Breakeven(s): " + ", ".join(f"{b:.2f}" for b in breakevens) + ".")
    if greeks:
        sentences.append(
            "Net Greeks: delta={delta}, gamma={gamma}, theta/day={theta}, vega={vega}, rho={rho}.".format(
                delta=_num(greeks.get("delta"), 2),
                gamma=_num(greeks.get("gamma"), 2),
                theta=_num(greeks.get("theta"), 2),
                vega=_num(greeks.get("vega"), 2),
                rho=_num(greeks.get("rho"), 2),
            )
        )
    extra = _warnings_and_assumptions(data)
    if extra:
        sentences.append(extra)
    return " ".join(sentences)


def explain_news_summary(data: dict[str, Any]) -> str:
    articles = data.get("articles")
    if not isinstance(articles, list) or not articles:
        return "No news articles were provided to summarize."
    sentiments = [a.get("sentiment") for a in articles if isinstance(a.get("sentiment"), (int, float))]
    sentences = [f"{len(articles)} article(s) covered."]
    if sentiments:
        avg = sum(sentiments) / len(sentiments)
        tone = "net positive" if avg > 0.1 else "net negative" if avg < -0.1 else "roughly neutral"
        sentences.append(f"Average sentiment score is {avg:.2f} ({tone}), from {len(sentiments)} scored article(s).")
    headlines = [a.get("headline") for a in articles[:5] if a.get("headline")]
    if headlines:
        sentences.append("Recent headlines: " + " | ".join(headlines) + ".")
    return " ".join(sentences)


def explain_overlooked_risks(data: dict[str, Any]) -> str:
    """Only ever echoes warnings/risk_factors/assumptions already present
    in `data` (including one level of nested StatResult-shaped sub-objects)
    — it does not analyze for new risks on its own.
    """
    risk_items: list[str] = []
    for key in ("warnings", "risk_factors", "assumptions"):
        values = data.get(key)
        if isinstance(values, list):
            risk_items.extend(str(v) for v in values)
    for key, value in data.items():
        if isinstance(value, dict):
            for subkey in ("warnings", "assumptions"):
                sub_values = value.get(subkey)
                if isinstance(sub_values, list):
                    risk_items.extend(f"[{key}] {v}" for v in sub_values)

    if not risk_items:
        return "No warnings, risk factors, or assumptions were flagged in the underlying analysis."
    unique_items = list(dict.fromkeys(risk_items))
    return (
        "This summary only surfaces what the underlying analysis already flagged — it does not "
        "identify new risks on its own. Flagged items: " + "; ".join(unique_items) + "."
    )


_FORMATTERS = {
    "signal": explain_signal,
    "stat_test": explain_stat_test,
    "pair_breakdown": explain_pair_breakdown,
    "options_structure": explain_options_structure,
    "news_summary": explain_news_summary,
    "overlooked_risks": explain_overlooked_risks,
}


class TemplateExplainer:
    name = "template"

    def explain(self, kind: str, data: dict[str, Any]) -> str:
        formatter = _FORMATTERS.get(kind)
        if formatter is None:
            raise ValueError(f"unknown explanation kind {kind!r}; expected one of {sorted(_FORMATTERS)}")
        return formatter(data)
