import pytest

from app.ai.template_explainer import TemplateExplainer

explainer = TemplateExplainer()


def test_explain_signal_includes_key_fields():
    data = {
        "symbol_a": "KO",
        "symbol_b": "PEP",
        "status": "triggered",
        "signal_type": "short_spread",
        "signal_strength": 2.34,
        "confidence": 0.87,
        "current_values": {"zscore": 2.34},
        "entry_condition": "|zscore| >= 2.0",
        "exit_condition": "|zscore| <= 0.5",
        "risk_factors": ["short sample size"],
        "warnings": [],
        "assumptions": [],
    }
    text = explainer.explain("signal", data)
    assert "KO/PEP" in text
    assert "triggered" in text
    assert "2.34" in text
    assert "87%" in text
    assert "short sample size" in text


def test_explain_signal_handles_missing_fields_gracefully():
    text = explainer.explain("signal", {"symbol_a": "KO", "symbol_b": "PEP", "status": "watching"})
    assert "KO/PEP" in text
    assert "watching" in text


def test_explain_stat_test_uses_interpretation_verbatim():
    data = {
        "result": True,
        "interpretation": "Engle-Granger t-stat=-3.5, p=0.02. Evidence of cointegration.",
        "statistics": {"t_statistic": -3.5, "n": 200},
        "significance": {"p_value": 0.02, "alpha": 0.05},
        "warnings": ["short sample"],
        "assumptions": ["linear relationship"],
    }
    text = explainer.explain("stat_test", data)
    assert data["interpretation"] in text
    assert "t_statistic=-3.5000" in text
    assert "0.0200" in text
    assert "short sample" in text
    assert "linear relationship" in text


def test_explain_stat_test_missing_interpretation():
    text = explainer.explain("stat_test", {})
    assert "No interpretation" in text


def test_explain_pair_breakdown_includes_correlation_and_subresults():
    data = {
        "symbol_a": "AAPL",
        "symbol_b": "MSFT",
        "correlation": -0.87,
        "hedge_ratio": 1.234,
        "cointegration": {"interpretation": "No evidence of cointegration."},
    }
    text = explainer.explain("pair_breakdown", data)
    assert "AAPL/MSFT" in text
    assert "-0.870" in text
    assert "1.2340" in text
    assert "No evidence of cointegration." in text


def test_explain_options_structure_unbounded_profit():
    data = {
        "strategy": "vertical_spread",
        "strategy_type": "relative_value",
        "net_cost": 300.0,
        "max_profit": None,
        "max_loss": -300.0,
        "breakevens": [103.0],
        "greeks": {"delta": 30.5, "gamma": 1.2, "theta": -0.5, "vega": 2.1, "rho": 0.3},
    }
    text = explainer.explain("options_structure", data)
    assert "vertical spread" in text
    assert "unbounded" in text
    assert "$300.00" in text
    assert "103.00" in text


def test_explain_news_summary_counts_and_sentiment():
    data = {
        "articles": [
            {"headline": "AAPL trades higher", "sentiment": 0.5},
            {"headline": "AAPL under pressure", "sentiment": -0.2},
        ]
    }
    text = explainer.explain("news_summary", data)
    assert "2 article(s)" in text
    assert "AAPL trades higher" in text


def test_explain_news_summary_empty():
    text = explainer.explain("news_summary", {"articles": []})
    assert "No news articles" in text


def test_explain_overlooked_risks_aggregates_nested_warnings():
    data = {
        "warnings": ["top-level warning"],
        "cointegration": {"warnings": ["short sample"], "assumptions": ["linearity"]},
    }
    text = explainer.explain("overlooked_risks", data)
    assert "top-level warning" in text
    assert "[cointegration] short sample" in text
    assert "[cointegration] linearity" in text
    assert "does not identify new risks" in text


def test_explain_overlooked_risks_nothing_flagged():
    text = explainer.explain("overlooked_risks", {})
    assert "No warnings, risk factors, or assumptions" in text


def test_explain_unknown_kind_raises():
    with pytest.raises(ValueError):
        explainer.explain("bogus_kind", {})


def test_explain_is_deterministic():
    data = {"symbol_a": "KO", "symbol_b": "PEP", "status": "watching"}
    assert explainer.explain("signal", data) == explainer.explain("signal", data)
