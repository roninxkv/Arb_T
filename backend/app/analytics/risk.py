"""Portfolio risk analytics: exposure, concentration, beta, volatility,
parametric VaR, drawdown, and neutrality checks (see PROJECT_SPEC.md
5.14). Pure functions over plain data — no DB/HTTP side effects
(ARCHITECTURE.md 3).
"""

from __future__ import annotations

import math

from scipy.stats import norm

from app.analytics.types import StatResult


def gross_exposure(market_values: dict[str, float]) -> float:
    return sum(abs(v) for v in market_values.values())


def net_exposure(market_values: dict[str, float]) -> float:
    return sum(market_values.values())


def concentration(market_values: dict[str, float]) -> dict[str, float | dict[str, float]]:
    """Max single-name weight and Herfindahl-Hirschman index (sum of
    squared weights, by gross exposure) — both standard concentration
    measures, HHI ranges from ~0 (fully diversified) to 1 (single name).
    """
    gross = gross_exposure(market_values)
    if gross == 0:
        return {"max_weight": 0.0, "herfindahl": 0.0, "weights": {}}
    weights = {s: abs(v) / gross for s, v in market_values.items()}
    return {
        "max_weight": max(weights.values()),
        "herfindahl": sum(w**2 for w in weights.values()),
        "weights": weights,
    }


def portfolio_beta(market_values: dict[str, float], symbol_betas: dict[str, float]) -> float:
    """Dollar-weighted portfolio beta: sum(weight_i * beta_i), where
    weight_i = market_value_i / gross_exposure — normalizes long/short
    books so weights are meaningful regardless of net exposure.
    """
    gross = gross_exposure(market_values)
    if gross == 0:
        raise ValueError("gross exposure is zero; portfolio beta is undefined")
    missing = set(market_values) - set(symbol_betas)
    if missing:
        raise ValueError(f"missing beta for symbols: {sorted(missing)}")
    return sum(market_values[s] / gross * symbol_betas[s] for s in market_values)


def portfolio_volatility(market_values: dict[str, float], cov_matrix: dict[tuple[str, str], float]) -> float:
    """Annualized portfolio volatility from a (already-annualized)
    covariance matrix: sqrt(w' Cov w), weights normalized by gross exposure.
    """
    gross = gross_exposure(market_values)
    if gross == 0:
        return 0.0
    symbols = list(market_values)
    weights = {s: market_values[s] / gross for s in symbols}
    variance = 0.0
    for i in symbols:
        for j in symbols:
            variance += weights[i] * weights[j] * cov_matrix[(i, j)]
    return math.sqrt(max(variance, 0.0))


def parametric_var(
    portfolio_value: float,
    annualized_vol: float,
    confidence: float = 0.95,
    horizon_days: int = 1,
) -> StatResult:
    """Parametric (variance-covariance / delta-normal) VaR: assumes
    portfolio returns are normally distributed. Not historical simulation
    or Monte Carlo — a real methodology choice worth stating up front,
    since parametric VaR understates tail risk for fat-tailed return
    distributions.
    """
    if annualized_vol < 0:
        raise ValueError("annualized_vol must be non-negative")
    if not 0 < confidence < 1:
        raise ValueError("confidence must be in (0, 1)")

    z = norm.ppf(confidence)
    horizon_vol = annualized_vol * math.sqrt(horizon_days / 252)
    var_amount = z * horizon_vol * abs(portfolio_value)

    return StatResult(
        result=var_amount,
        interpretation=(
            f"At {confidence:.0%} confidence, the portfolio is not expected to lose more than "
            f"${var_amount:,.2f} over the next {horizon_days} trading day(s), under a parametric "
            "(normal-distribution) VaR model."
        ),
        statistics={
            "z_score": float(z),
            "horizon_vol": horizon_vol,
            "annualized_vol": annualized_vol,
            "portfolio_value": portfolio_value,
        },
        significance={"confidence": confidence},
        warnings=["parametric VaR assumes normally-distributed returns and understates tail/fat-tail risk"],
        assumptions=[
            "returns are i.i.d. and normally distributed",
            "volatility is constant over the VaR horizon",
            "no methodology for historical simulation or Monte Carlo VaR is implemented",
        ],
    )


def max_drawdown(equity_curve: list[float]) -> float:
    if not equity_curve:
        raise ValueError("equity_curve must be non-empty")
    peak = equity_curve[0]
    worst = 0.0
    for value in equity_curve:
        peak = max(peak, value)
        drawdown = (value - peak) / peak if peak > 0 else 0.0
        worst = min(worst, drawdown)
    return worst


def neutrality_checks(
    net_exp: float,
    gross_exp: float,
    beta: float,
    sector_weights: dict[str, float],
    dollar_threshold: float = 0.05,
    beta_threshold: float = 0.15,
    sector_threshold: float = 0.40,
) -> dict:
    dollar_neutral = True if gross_exp == 0 else abs(net_exp) <= dollar_threshold * gross_exp
    beta_neutral = abs(beta) <= beta_threshold
    max_sector_weight = max(sector_weights.values()) if sector_weights else 0.0
    sector_neutral = max_sector_weight <= sector_threshold

    return {
        "dollar_neutral": dollar_neutral,
        "beta_neutral": beta_neutral,
        "sector_neutral": sector_neutral,
        "max_sector_weight": max_sector_weight,
        "thresholds": {"dollar": dollar_threshold, "beta": beta_threshold, "sector": sector_threshold},
    }
