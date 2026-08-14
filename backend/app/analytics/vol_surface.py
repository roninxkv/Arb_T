"""Volatility surface and regime analytics: IV percentile/rank, IV vs RV,
term structure, skew, historical vol regimes, and dispersion (see
PROJECT_SPEC.md 5.6). Pure functions — no DB/HTTP side effects
(ARCHITECTURE.md 3).

Event/earnings vol is intentionally not implemented here: it needs a real
earnings-calendar/events data source (see PROJECT_SPEC.md 5.11, deferred to
the Phase 6 news system) — faking one would violate the "never fabricate
data" rule in CLAUDE.md, so it's surfaced as unavailable rather than guessed.
"""

from __future__ import annotations

import pandas as pd

from app.analytics.regression import linear_regression
from app.analytics.types import StatResult


def iv_percentile(current_iv: float, historical_iv: pd.Series | list[float]) -> float:
    """% of historical observations at or below the current IV."""
    hist = pd.Series(historical_iv).dropna()
    if len(hist) == 0:
        raise ValueError("historical_iv must be non-empty")
    return float((hist <= current_iv).mean() * 100)


def iv_rank(current_iv: float, historical_iv: pd.Series | list[float]) -> float:
    """Where current IV sits within its historical [min, max] range, as a
    0-100 scale. Unlike percentile, this ignores the shape of the
    distribution — the two commonly disagree and both are shown together.
    """
    hist = pd.Series(historical_iv).dropna()
    if len(hist) == 0:
        raise ValueError("historical_iv must be non-empty")
    lo, hi = float(hist.min()), float(hist.max())
    if hi == lo:
        raise ValueError("historical_iv has zero range; rank is undefined")
    return float((current_iv - lo) / (hi - lo) * 100)


def iv_vs_rv(current_iv: float, realized_vol: float) -> dict[str, float]:
    if realized_vol <= 0:
        raise ValueError("realized_vol must be positive")
    return {
        "iv": current_iv,
        "rv": realized_vol,
        "spread": current_iv - realized_vol,
        "ratio": current_iv / realized_vol,
    }


def term_structure_slope(
    years_to_expiry: pd.Series | list[float], atm_iv: pd.Series | list[float]
) -> StatResult:
    """Fits IV (per expiration, ATM or near-ATM) against time to expiry.
    Positive slope = contango (longer-dated IV richer); negative =
    backwardation (near-dated IV richer, often a stress/event signal).
    """
    reg = linear_regression(years_to_expiry, atm_iv)
    slope = reg.result["slope"]
    if slope > 1e-6:
        shape = "upward-sloping (contango) — longer-dated options carry richer IV"
    elif slope < -1e-6:
        shape = "downward-sloping (backwardation) — near-dated options carry richer IV, often a stress signal"
    else:
        shape = "flat"
    return StatResult(
        result={"slope": slope, "intercept": reg.result["intercept"]},
        interpretation=(
            f"IV term structure is {shape} (slope={slope:.4f} vol points/year, "
            f"R²={reg.statistics['r_squared']:.3f})."
        ),
        statistics=reg.statistics,
        significance=reg.significance,
        warnings=reg.warnings,
        assumptions=[*reg.assumptions, "fit uses one (ATM or near-ATM) IV observation per expiration"],
    )


def skew_slope(
    log_moneyness: pd.Series | list[float], iv: pd.Series | list[float]
) -> StatResult:
    """Fits IV against log-moneyness — `app.analytics.options.moneyness`,
    i.e. ln(spot/strike) — at a single expiration. Positive slope = the
    standard equity-index-like skew (IV rises as ln(spot/strike) rises,
    i.e. as strike falls below spot: downside/put strikes carry richer IV
    than upside/call strikes).
    """
    reg = linear_regression(log_moneyness, iv)
    slope = reg.result["slope"]
    if slope > 1e-6:
        shape = "negative (equity-like) skew — downside strikes carry richer IV"
    elif slope < -1e-6:
        shape = "positive skew — upside strikes carry richer IV"
    else:
        shape = "flat / no skew"
    return StatResult(
        result={"slope": slope, "intercept": reg.result["intercept"]},
        interpretation=(
            f"Volatility skew is {shape} (slope={slope:.4f} vol points per unit "
            f"log-moneyness, R²={reg.statistics['r_squared']:.3f})."
        ),
        statistics=reg.statistics,
        significance=reg.significance,
        warnings=reg.warnings,
        assumptions=[*reg.assumptions, "fit uses a single expiration's strikes only (a smile/skew slice, not the full surface)"],
    )


def volatility_regime(current_rv: float, historical_rv: pd.Series | list[float]) -> StatResult:
    hist = pd.Series(historical_rv).dropna()
    if len(hist) < 10:
        raise ValueError("need at least 10 historical realized-vol observations")

    percentile = float((hist <= current_rv).mean() * 100)
    if percentile < 25:
        regime = "low"
    elif percentile < 75:
        regime = "normal"
    elif percentile < 90:
        regime = "elevated"
    else:
        regime = "high"

    warnings: list[str] = []
    if len(hist) < 60:
        warnings.append(f"only {len(hist)} historical observations; regime classification is noisy")

    return StatResult(
        result=regime,
        interpretation=(
            f"Current realized vol ({current_rv:.2%}) sits at the {percentile:.0f}th "
            f"percentile of its own trailing history — classified as a '{regime}' regime."
        ),
        statistics={
            "percentile": percentile,
            "current_rv": current_rv,
            "historical_mean": float(hist.mean()),
            "historical_std": float(hist.std()),
            "n": len(hist),
        },
        significance={},
        warnings=warnings,
        assumptions=[
            "regime thresholds are fixed percentile bands (25/75/90) of the symbol's own "
            "history, not a fitted regime-switching model",
        ],
    )


def dispersion_analysis(
    index_iv: float, component_ivs: dict[str, float], weights: dict[str, float]
) -> StatResult:
    """Approximate average implied correlation from an index's IV versus
    its components' weighted-average IV: implied_corr ≈ index_var /
    weighted_avg_component_var. Low implied correlation relative to
    realized/historical norms is the classic dispersion-trade setup (long
    single-name vol, short index vol) — see PROJECT_SPEC.md 5.6/5.7.
    """
    if set(component_ivs) != set(weights):
        raise ValueError("component_ivs and weights must cover the same symbols")
    if not component_ivs:
        raise ValueError("component_ivs must be non-empty")

    total_w = sum(weights.values())
    if total_w <= 0:
        raise ValueError("weights must sum to a positive number")
    norm_weights = {s: w / total_w for s, w in weights.items()}

    weighted_avg_iv = sum(norm_weights[s] * component_ivs[s] for s in component_ivs)
    if weighted_avg_iv <= 0:
        raise ValueError("weighted-average component IV must be positive")

    raw_corr = (index_iv**2) / (weighted_avg_iv**2)
    implied_corr = min(max(raw_corr, 0.0), 1.0)

    warnings: list[str] = []
    if raw_corr > 1.0 or raw_corr < 0.0:
        warnings.append(
            f"raw implied correlation {raw_corr:.2f} fell outside [0, 1] and was clipped — "
            "likely a data/model inconsistency rather than a real dispersion signal"
        )

    return StatResult(
        result=implied_corr,
        interpretation=(
            f"Approximate average implied correlation ≈ {implied_corr:.2f} "
            f"(index IV {index_iv:.2%} vs weighted single-name IV {weighted_avg_iv:.2%}). "
            + (
                "Low implied correlation is the classic dispersion-trade setup (long "
                "single-name vol, short index vol)."
                if implied_corr < 0.5
                else "Implied correlation is not obviously low here."
            )
        ),
        statistics={
            "index_iv": index_iv,
            "weighted_avg_component_iv": weighted_avg_iv,
            "raw_implied_correlation": raw_corr,
        },
        significance={},
        warnings=warnings,
        assumptions=[
            "uses the simplified dispersion approximation implied_corr ≈ index_variance / "
            "weighted-average-single-name-variance, i.e. assumes uniform pairwise correlation",
            "not a substitute for a full pairwise correlation matrix",
        ],
    )
