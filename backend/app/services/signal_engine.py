"""Signal state machine + orchestration.

`next_status` is the pure state-transition function: watching -> candidate
-> triggered -> open -> closed/invalidated (see PROJECT_SPEC.md 5.9).
`refresh_signals` is the thin orchestration layer that fetches prices
through the provider, computes the evidence via `app/analytics`, and
upserts one `Signal` row per tracked pair — no signal is ever surfaced
without the evidence that produced it.
"""

from __future__ import annotations

from dataclasses import asdict
from datetime import date

import pandas as pd
from sqlalchemy.orm import Session

from app.analytics.cointegration import adf_test, engle_granger_cointegration, half_life
from app.analytics.correlation import correlation
from app.analytics.spread import spread, static_hedge_ratio, zscore
from app.models.signal import Signal
from app.providers.base import MarketDataProvider

MIN_BARS = 40
ACTIVE_STATUSES = ("triggered", "open")


def next_status(
    previous_status: str | None,
    is_cointegrated: bool,
    zscore_value: float,
    candidate_z: float = 1.5,
    entry_z: float = 2.0,
    exit_z: float = 0.5,
) -> str:
    """Advance a signal's status by one evaluation step.

    A pair only ever moves to `invalidated` out of an active position
    (triggered/open) when the cointegration evidence breaks down mid-trade
    — that is the risk event the state is meant to flag. Outside of an
    active position, a lack of cointegration just means "keep watching".
    """
    if not (0 <= exit_z <= candidate_z <= entry_z):
        raise ValueError("thresholds must satisfy 0 <= exit_z <= candidate_z <= entry_z")

    az = abs(zscore_value)

    if previous_status in ACTIVE_STATUSES:
        if not is_cointegrated:
            return "invalidated"
        if az <= exit_z:
            return "closed"
        return "open"

    if not is_cointegrated:
        return "watching"
    if az >= entry_z:
        return "triggered"
    if az >= candidate_z:
        return "candidate"
    return "watching"


def _closes_by_ts(bars) -> pd.Series:
    return pd.Series({b.ts: b.close for b in bars}).sort_index()


def refresh_signals(
    db: Session,
    provider: MarketDataProvider,
    pairs: list[tuple[str, str]],
    start: date,
    end: date,
    window: int = 30,
    strategy: str = "pairs_mean_reversion",
    candidate_z: float = 1.5,
    entry_z: float = 2.0,
    exit_z: float = 0.5,
) -> list[Signal]:
    updated: list[Signal] = []

    for symbol_a, symbol_b in pairs:
        symbol_a, symbol_b = symbol_a.strip().upper(), symbol_b.strip().upper()
        bars_a = provider.get_historical_bars(symbol_a, start, end)
        bars_b = provider.get_historical_bars(symbol_b, start, end)
        if not bars_a or not bars_b:
            continue

        aligned = pd.concat(
            [_closes_by_ts(bars_a).rename("a"), _closes_by_ts(bars_b).rename("b")],
            axis=1,
            join="inner",
        ).dropna()
        if len(aligned) < max(window * 2, MIN_BARS):
            continue
        a, b = aligned["a"], aligned["b"]

        hedge_ratio = static_hedge_ratio(a, b)
        spread_series = spread(a, b, hedge_ratio)
        coint = engle_granger_cointegration(a, b)
        adf = adf_test(spread_series)
        try:
            hl = half_life(spread_series)
        except ValueError:
            hl = None
        z_series = zscore(spread_series, window)
        current_z = float(z_series.iloc[-1])

        existing = (
            db.query(Signal)
            .filter_by(strategy=strategy, symbol_a=symbol_a, symbol_b=symbol_b)
            .one_or_none()
        )
        status = next_status(
            existing.status if existing else None,
            coint.result,
            current_z,
            candidate_z,
            entry_z,
            exit_z,
        )
        signal_type = "short_spread" if current_z > 0 else "long_spread"

        current_values = {
            "zscore": current_z,
            "hedge_ratio": hedge_ratio,
            "correlation": correlation(a, b),
        }
        evidence = {
            "cointegration": asdict(coint),
            "adf_on_spread": asdict(adf),
            "half_life": asdict(hl) if hl else None,
        }
        risk_factors = list(coint.warnings) + list(adf.warnings)

        if existing:
            existing.status = status
            existing.signal_type = signal_type
            existing.signal_strength = abs(current_z)
            existing.confidence = 1 - coint.significance["p_value"]
            existing.entry_condition = f"|zscore| >= {entry_z}"
            existing.exit_condition = f"|zscore| <= {exit_z}"
            existing.current_values = current_values
            existing.evidence = evidence
            existing.risk_factors = risk_factors
            row = existing
        else:
            row = Signal(
                strategy=strategy,
                symbol_a=symbol_a,
                symbol_b=symbol_b,
                status=status,
                signal_type=signal_type,
                signal_strength=abs(current_z),
                confidence=1 - coint.significance["p_value"],
                entry_condition=f"|zscore| >= {entry_z}",
                exit_condition=f"|zscore| <= {exit_z}",
                current_values=current_values,
                historical_context={},
                risk_factors=risk_factors,
                evidence=evidence,
            )
            db.add(row)
        updated.append(row)

    db.commit()
    for row in updated:
        db.refresh(row)
    return updated
