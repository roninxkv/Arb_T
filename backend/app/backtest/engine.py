"""Pairs mean-reversion backtesting engine. Pure function over price
series in, structured result out — no DB/HTTP side effects (see
ARCHITECTURE.md 3).

Entry/exit is driven by the z-score of the spread `a - hedge_ratio * b`,
where both the hedge ratio and z-score are computed from trailing rolling
windows only (see `BacktestResult.assumptions` for the exact no-look-ahead
and execution-price conventions).
"""

from __future__ import annotations

import pandas as pd

from app.analytics.spread import rolling_hedge_ratio, spread as compute_spread, zscore
from app.backtest.metrics import compute_metrics
from app.backtest.types import BacktestParams, BacktestResult, EquityPoint, Trade


def run_pairs_backtest(
    price_a: pd.Series, price_b: pd.Series, params: BacktestParams
) -> BacktestResult:
    aligned = pd.concat(
        [price_a.rename("a"), price_b.rename("b")], axis=1, join="inner"
    ).dropna()
    min_bars = params.window * 2 + 5
    if len(aligned) < min_bars:
        raise ValueError(
            f"need at least {min_bars} overlapping bars for window={params.window}, "
            f"got {len(aligned)}"
        )
    a, b = aligned["a"], aligned["b"]

    hr_series = rolling_hedge_ratio(a, b, params.window)
    spread_series = compute_spread(a, b, hr_series)
    z_series = zscore(spread_series, params.window)

    idx = z_series.index
    a_sim, b_sim, hr_sim = a.loc[idx], b.loc[idx], hr_series.loc[idx]

    cost_rate = (params.transaction_cost_bps + params.slippage_bps) / 10_000

    equity = params.initial_capital
    peak = equity
    position: dict | None = None
    trades: list[Trade] = []
    equity_curve: list[EquityPoint] = []
    prev_price_a: float | None = None
    prev_price_b: float | None = None

    for i, ts in enumerate(idx):
        price_a_t = float(a_sim.iloc[i])
        price_b_t = float(b_sim.iloc[i])
        z = float(z_series.iloc[i])
        hr_t = float(hr_sim.iloc[i])

        if position is not None and prev_price_a is not None:
            bar_pnl = position["shares_a"] * (price_a_t - prev_price_a) + position[
                "shares_b"
            ] * (price_b_t - prev_price_b)
            equity += bar_pnl

        if position is not None:
            holding = i - position["entry_idx"]
            exit_reason = None
            if abs(z) <= params.exit_z:
                exit_reason = "exit_threshold"
            elif abs(z) >= params.stop_z:
                exit_reason = "stop"
            elif params.max_holding_period is not None and holding >= params.max_holding_period:
                exit_reason = "max_holding_period"
            elif i == len(idx) - 1:
                exit_reason = "end_of_data"

            if exit_reason:
                notional = (
                    abs(position["shares_a"]) * price_a_t
                    + abs(position["shares_b"]) * price_b_t
                )
                equity -= notional * cost_rate
                pnl_total = equity - position["entry_equity"]
                trades.append(
                    Trade(
                        entry_ts=position["entry_ts"],
                        exit_ts=ts,
                        direction=position["direction"],
                        entry_zscore=position["entry_z"],
                        exit_zscore=z,
                        hedge_ratio=position["hedge_ratio"],
                        shares_a=position["shares_a"],
                        shares_b=position["shares_b"],
                        entry_price_a=position["entry_price_a"],
                        entry_price_b=position["entry_price_b"],
                        exit_price_a=price_a_t,
                        exit_price_b=price_b_t,
                        pnl=pnl_total,
                        return_pct=pnl_total / position["notional_a"],
                        holding_period=holding,
                        exit_reason=exit_reason,
                    )
                )
                position = None

        if position is None and i < len(idx) - 1 and abs(z) >= params.entry_z:
            direction = "short_spread" if z > 0 else "long_spread"
            notional_a = equity * params.position_size_pct
            shares_a = notional_a / price_a_t
            if direction == "short_spread":
                shares_a = -shares_a
            shares_b = -hr_t * shares_a

            entry_notional = abs(shares_a) * price_a_t + abs(shares_b) * price_b_t
            equity -= entry_notional * cost_rate

            position = {
                "direction": direction,
                "entry_idx": i,
                "entry_ts": ts,
                "entry_z": z,
                "entry_price_a": price_a_t,
                "entry_price_b": price_b_t,
                "hedge_ratio": hr_t,
                "shares_a": shares_a,
                "shares_b": shares_b,
                "notional_a": abs(notional_a),
                "entry_equity": equity,
            }

        peak = max(peak, equity)
        drawdown = (equity - peak) / peak if peak > 0 else 0.0
        equity_curve.append(EquityPoint(ts=ts, equity=equity, drawdown=drawdown))

        prev_price_a, prev_price_b = price_a_t, price_b_t

    warnings: list[str] = []
    if len(trades) < 5:
        warnings.append(f"only {len(trades)} trades in this backtest; performance metrics are unreliable")

    metrics = compute_metrics(equity_curve, trades)

    return BacktestResult(
        params=params,
        trades=trades,
        equity_curve=equity_curve,
        metrics=metrics,
        warnings=warnings,
    )
