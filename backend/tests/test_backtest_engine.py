import numpy as np
import pandas as pd
import pytest

from app.backtest.engine import run_pairs_backtest
from app.backtest.metrics import compute_metrics
from app.backtest.types import BacktestParams


def _synthetic_pair(n: int = 400) -> tuple[pd.Series, pd.Series]:
    """Deterministic pair: b has its own trend + cycle; a is ~2x b plus a
    slower, distinct oscillation that becomes the mean-reverting spread
    signal once the ~2x relationship is regressed out.
    """
    t = np.arange(n)
    idx = pd.date_range("2023-01-01", periods=n, freq="B")
    b = pd.Series(100 + 0.3 * t + 5 * np.sin(t * 0.1), index=idx)
    a = pd.Series(2.0 * b.to_numpy() - 100 + 6 * np.sin(t * 0.04), index=idx)
    return a, b


def test_backtest_produces_trades_and_matching_equity_curve_length():
    a, b = _synthetic_pair()
    params = BacktestParams(window=30, entry_z=1.5, exit_z=0.5, stop_z=4.0)
    result = run_pairs_backtest(a, b, params)

    assert len(result.trades) > 0
    # equity curve covers every bar once hedge-ratio + z-score warm-up is dropped
    assert len(result.equity_curve) == len(a) - 2 * params.window + 2


def test_trades_respect_entry_and_exit_thresholds():
    a, b = _synthetic_pair()
    params = BacktestParams(window=30, entry_z=1.5, exit_z=0.5, stop_z=4.0)
    result = run_pairs_backtest(a, b, params)

    for trade in result.trades:
        assert abs(trade.entry_zscore) >= params.entry_z - 1e-9
        if trade.exit_reason == "exit_threshold":
            assert abs(trade.exit_zscore) <= params.exit_z + 1e-9
        elif trade.exit_reason == "stop":
            assert abs(trade.exit_zscore) >= params.stop_z - 1e-9
        assert trade.direction in ("long_spread", "short_spread")
        assert trade.holding_period >= 1


def test_transaction_costs_reduce_pnl_without_changing_trade_timing():
    a, b = _synthetic_pair()
    free = BacktestParams(window=30, entry_z=1.5, transaction_cost_bps=0, slippage_bps=0)
    costly = BacktestParams(window=30, entry_z=1.5, transaction_cost_bps=50, slippage_bps=50)

    result_free = run_pairs_backtest(a, b, free)
    result_costly = run_pairs_backtest(a, b, costly)

    assert [t.entry_ts for t in result_free.trades] == [t.entry_ts for t in result_costly.trades]
    assert sum(t.pnl for t in result_costly.trades) < sum(t.pnl for t in result_free.trades)


def test_raises_on_insufficient_data():
    idx = pd.date_range("2023-01-01", periods=20, freq="B")
    a = pd.Series(np.arange(20, dtype=float), index=idx)
    b = pd.Series(np.arange(20, dtype=float), index=idx)
    with pytest.raises(ValueError):
        run_pairs_backtest(a, b, BacktestParams(window=30))


def test_metrics_keys_present_and_bounded():
    a, b = _synthetic_pair()
    result = run_pairs_backtest(a, b, BacktestParams(window=30, entry_z=1.5))

    expected_keys = {
        "total_return",
        "annualized_return",
        "annualized_volatility",
        "sharpe",
        "sortino",
        "max_drawdown",
        "calmar",
        "win_rate",
        "profit_factor",
        "avg_trade_pnl",
        "median_trade_pnl",
        "turnover",
        "exposure",
        "trade_count",
        "avg_holding_period",
        "avg_entry_zscore",
        "avg_exit_zscore",
    }
    assert expected_keys.issubset(result.metrics.keys())
    assert 0.0 <= result.metrics["win_rate"] <= 1.0
    assert result.metrics["max_drawdown"] <= 0.0
    assert result.metrics["trade_count"] == len(result.trades)


def test_compute_metrics_raises_on_empty_equity_curve():
    with pytest.raises(ValueError):
        compute_metrics([], [])
