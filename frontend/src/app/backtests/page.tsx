"use client";

import { useEffect, useState } from "react";

import { LineChart } from "@/components/charts/LineChart";
import { TickerSearch } from "@/components/search/TickerSearch";
import { createBacktest, getBacktest, listBacktests } from "@/lib/api";
import type { BacktestRead, BacktestSummary } from "@/types/api";

const METRIC_LABELS: [string, string][] = [
  ["total_return", "Total Return"],
  ["annualized_return", "Ann. Return"],
  ["sharpe", "Sharpe"],
  ["sortino", "Sortino"],
  ["max_drawdown", "Max Drawdown"],
  ["calmar", "Calmar"],
  ["win_rate", "Win Rate"],
  ["profit_factor", "Profit Factor"],
  ["trade_count", "Trades"],
  ["avg_holding_period", "Avg Hold (bars)"],
  ["exposure", "Exposure"],
  ["turnover", "Turnover"],
];

function fmtMetric(key: string, v: number | null | undefined) {
  if (v === null || v === undefined || Number.isNaN(v)) return "n/a";
  if (["total_return", "annualized_return", "max_drawdown", "win_rate", "exposure"].includes(key)) {
    return `${(v * 100).toFixed(2)}%`;
  }
  return v.toFixed(2);
}

export default function BacktestsPage() {
  const [symbolA, setSymbolA] = useState("KO");
  const [symbolB, setSymbolB] = useState("PEP");
  const [window_, setWindow] = useState(30);
  const [entryZ, setEntryZ] = useState(2.0);
  const [exitZ, setExitZ] = useState(0.5);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [history, setHistory] = useState<BacktestSummary[]>([]);
  const [active, setActive] = useState<BacktestRead | null>(null);

  function loadHistory() {
    listBacktests().then(setHistory).catch(() => {});
  }

  useEffect(() => {
    loadHistory();
  }, []);

  function run() {
    setRunning(true);
    setError(null);
    createBacktest({
      symbol_a: symbolA,
      symbol_b: symbolB,
      window: window_,
      entry_z: entryZ,
      exit_z: exitZ,
    })
      .then((result) => {
        setActive(result);
        loadHistory();
      })
      .catch((e: Error) => setError(e.message))
      .finally(() => setRunning(false));
  }

  function loadPast(id: number) {
    getBacktest(id).then(setActive).catch((e: Error) => setError(e.message));
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <h1 style={{ fontSize: 18, fontWeight: 600, margin: 0 }}>Backtests</h1>

      <div className="panel" style={{ display: "flex", gap: 16, alignItems: "flex-end", flexWrap: "wrap" }}>
        <div>
          <div className="text-dim" style={{ fontSize: 11, marginBottom: 2 }}>
            Symbol A
          </div>
          <TickerSearch onSelect={setSymbolA} />
        </div>
        <div>
          <div className="text-dim" style={{ fontSize: 11, marginBottom: 2 }}>
            Symbol B
          </div>
          <TickerSearch onSelect={setSymbolB} />
        </div>
        <div>
          <div className="text-dim" style={{ fontSize: 11, marginBottom: 2 }}>
            Window
          </div>
          <input type="number" min={3} max={250} value={window_} onChange={(e) => setWindow(Number(e.target.value))} style={{ width: 70 }} />
        </div>
        <div>
          <div className="text-dim" style={{ fontSize: 11, marginBottom: 2 }}>
            Entry |Z|
          </div>
          <input type="number" step={0.1} value={entryZ} onChange={(e) => setEntryZ(Number(e.target.value))} style={{ width: 70 }} />
        </div>
        <div>
          <div className="text-dim" style={{ fontSize: 11, marginBottom: 2 }}>
            Exit |Z|
          </div>
          <input type="number" step={0.1} value={exitZ} onChange={(e) => setExitZ(Number(e.target.value))} style={{ width: 70 }} />
        </div>
        <div className="mono" style={{ fontSize: 12 }}>
          {symbolA} / {symbolB}
        </div>
        <button onClick={run} disabled={running}>
          {running ? "Running..." : "Run backtest"}
        </button>
      </div>

      {error && <div className="panel text-red">{error}</div>}

      {active && (
        <>
          <div className="panel">
            <div className="text-dim" style={{ fontSize: 12, marginBottom: 8 }}>
              {active.symbol_a}/{active.symbol_b} · {active.start} → {active.end}
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(6, 1fr)", gap: 12 }} className="mono">
              {METRIC_LABELS.map(([key, label]) => (
                <div key={key}>
                  <div className="text-dim" style={{ fontSize: 11 }}>
                    {label}
                  </div>
                  <div style={{ fontSize: 14, fontWeight: 600 }}>{fmtMetric(key, active.metrics[key])}</div>
                </div>
              ))}
            </div>
            {active.warnings.length > 0 && (
              <div className="text-red" style={{ fontSize: 11, marginTop: 8 }}>
                {active.warnings.map((w) => (
                  <div key={w}>Warning: {w}</div>
                ))}
              </div>
            )}
          </div>

          <div className="panel">
            <div className="text-dim" style={{ fontSize: 12, marginBottom: 8 }}>
              Equity curve
            </div>
            <LineChart
              series={[
                {
                  name: "equity",
                  color: "#3fbf7f",
                  data: active.equity_curve.map((p) => ({ ts: p.ts, value: p.equity })),
                },
              ]}
            />
          </div>

          <div className="panel">
            <div className="text-dim" style={{ fontSize: 12, marginBottom: 8 }}>
              Drawdown
            </div>
            <LineChart
              series={[
                {
                  name: "drawdown",
                  color: "#e5534b",
                  data: active.equity_curve.map((p) => ({ ts: p.ts, value: p.drawdown * 100 })),
                },
              ]}
            />
          </div>

          <div className="panel" style={{ padding: 0, overflowX: "auto" }}>
            <div className="text-dim" style={{ fontSize: 12, padding: "10px 10px 0" }}>
              Trades ({active.trades.length})
            </div>
            <table className="mono" style={{ width: "100%", borderCollapse: "collapse", fontSize: 12, marginTop: 8 }}>
              <thead>
                <tr style={{ textAlign: "left", borderBottom: "1px solid var(--border)" }}>
                  {["Direction", "Entry", "Exit", "Entry Z", "Exit Z", "PnL", "Return", "Bars", "Reason"].map((h) => (
                    <th key={h} style={{ padding: "6px 10px", fontWeight: 600 }}>
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {active.trades.map((t, i) => (
                  <tr key={i} style={{ borderBottom: "1px solid var(--border)" }}>
                    <td style={{ padding: "6px 10px" }}>{t.direction}</td>
                    <td style={{ padding: "6px 10px" }} className="text-dim">
                      {new Date(t.entry_ts).toLocaleDateString()}
                    </td>
                    <td style={{ padding: "6px 10px" }} className="text-dim">
                      {new Date(t.exit_ts).toLocaleDateString()}
                    </td>
                    <td style={{ padding: "6px 10px" }}>{t.entry_zscore.toFixed(2)}</td>
                    <td style={{ padding: "6px 10px" }}>{t.exit_zscore.toFixed(2)}</td>
                    <td style={{ padding: "6px 10px" }} className={t.pnl >= 0 ? "text-green" : "text-red"}>
                      {t.pnl.toFixed(2)}
                    </td>
                    <td style={{ padding: "6px 10px" }} className={t.return_pct >= 0 ? "text-green" : "text-red"}>
                      {(t.return_pct * 100).toFixed(2)}%
                    </td>
                    <td style={{ padding: "6px 10px" }}>{t.holding_period}</td>
                    <td style={{ padding: "6px 10px" }} className="text-dim">
                      {t.exit_reason}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            {active.trades.length === 0 && (
              <div className="text-dim" style={{ padding: 12, fontSize: 12 }}>
                No trades triggered over this period.
              </div>
            )}
          </div>
        </>
      )}

      <div className="panel" style={{ padding: 0, overflowX: "auto" }}>
        <div className="text-dim" style={{ fontSize: 12, padding: "10px 10px 0" }}>
          History
        </div>
        <table className="mono" style={{ width: "100%", borderCollapse: "collapse", fontSize: 12, marginTop: 8 }}>
          <thead>
            <tr style={{ textAlign: "left", borderBottom: "1px solid var(--border)" }}>
              {["Pair", "Range", "Sharpe", "Total Return", "Max DD", "Trades", "Run at"].map((h) => (
                <th key={h} style={{ padding: "6px 10px", fontWeight: 600 }}>
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {history.map((b) => (
              <tr
                key={b.id}
                style={{ borderBottom: "1px solid var(--border)", cursor: "pointer" }}
                onClick={() => loadPast(b.id)}
              >
                <td style={{ padding: "6px 10px" }}>
                  {b.symbol_a}/{b.symbol_b}
                </td>
                <td style={{ padding: "6px 10px" }} className="text-dim">
                  {b.start} → {b.end}
                </td>
                <td style={{ padding: "6px 10px" }}>{fmtMetric("sharpe", b.metrics.sharpe)}</td>
                <td style={{ padding: "6px 10px" }}>{fmtMetric("total_return", b.metrics.total_return)}</td>
                <td style={{ padding: "6px 10px" }}>{fmtMetric("max_drawdown", b.metrics.max_drawdown)}</td>
                <td style={{ padding: "6px 10px" }}>{b.metrics.trade_count}</td>
                <td style={{ padding: "6px 10px" }} className="text-dim">
                  {new Date(b.created_at).toLocaleString()}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {history.length === 0 && (
          <div className="text-dim" style={{ padding: 12, fontSize: 12 }}>
            No backtests run yet.
          </div>
        )}
      </div>
    </div>
  );
}
