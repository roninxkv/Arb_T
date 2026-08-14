"use client";

import { Fragment, useEffect, useState } from "react";

import { ExplainButton } from "@/components/explain/ExplainButton";
import { StatResultCard } from "@/components/pairs/StatResultCard";
import { listSignals, listWatchlists, refreshSignals } from "@/lib/api";
import type { Signal, SignalStatus, Watchlist } from "@/types/api";

const STATUSES: SignalStatus[] = ["watching", "candidate", "triggered", "open", "closed", "invalidated"];

const STATUS_COLOR: Record<SignalStatus, string> = {
  watching: "text-dim",
  candidate: "text-dim",
  triggered: "text-green",
  open: "text-green",
  closed: "text-dim",
  invalidated: "text-red",
};

export default function SignalsPage() {
  const [signals, setSignals] = useState<Signal[]>([]);
  const [watchlists, setWatchlists] = useState<Watchlist[]>([]);
  const [watchlistName, setWatchlistName] = useState("");
  const [statusFilter, setStatusFilter] = useState<SignalStatus | "">("");
  const [expanded, setExpanded] = useState<number | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function load() {
    listSignals(statusFilter || undefined).then(setSignals).catch((e: Error) => setError(e.message));
  }

  useEffect(() => {
    load();
    listWatchlists().then(setWatchlists).catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [statusFilter]);

  function doRefresh() {
    setRefreshing(true);
    setError(null);
    refreshSignals(watchlistName ? { watchlist: watchlistName } : {})
      .then(() => load())
      .catch((e: Error) => setError(e.message))
      .finally(() => setRefreshing(false));
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
        <h1 style={{ fontSize: 18, fontWeight: 600, margin: 0 }}>Signals</h1>
        <div style={{ display: "flex", gap: 12, alignItems: "flex-end" }}>
          <div>
            <div className="text-dim" style={{ fontSize: 11, marginBottom: 2 }}>
              Universe to refresh
            </div>
            <select
              value={watchlistName}
              onChange={(e) => setWatchlistName(e.target.value)}
              style={{ minWidth: 180 }}
            >
              <option value="">Default mock universe</option>
              {watchlists.map((w) => (
                <option key={w.id} value={w.name}>
                  {w.name}
                </option>
              ))}
            </select>
          </div>
          <button onClick={doRefresh} disabled={refreshing}>
            {refreshing ? "Refreshing..." : "Refresh signals"}
          </button>
        </div>
      </div>

      <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
        <button onClick={() => setStatusFilter("")} className={statusFilter === "" ? "mono" : "mono text-dim"}>
          all ({signals.length})
        </button>
        {STATUSES.map((s) => (
          <button key={s} onClick={() => setStatusFilter(s)} className={statusFilter === s ? "mono" : "mono text-dim"}>
            {s}
          </button>
        ))}
      </div>

      {error && <div className="panel text-red">{error}</div>}

      <div className="panel" style={{ padding: 0, overflowX: "auto" }}>
        <table className="mono" style={{ width: "100%", borderCollapse: "collapse", fontSize: 12 }}>
          <thead>
            <tr style={{ textAlign: "left", borderBottom: "1px solid var(--border)" }}>
              {["Pair", "Status", "Type", "Z-score", "Confidence", "Updated"].map((h) => (
                <th key={h} style={{ padding: "8px 10px", fontWeight: 600 }}>
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {signals.map((s) => (
              <Fragment key={s.id}>
                <tr
                  style={{ borderBottom: "1px solid var(--border)", cursor: "pointer" }}
                  onClick={() => setExpanded(expanded === s.id ? null : s.id)}
                >
                  <td style={{ padding: "6px 10px" }}>
                    {s.symbol_a}/{s.symbol_b}
                  </td>
                  <td style={{ padding: "6px 10px" }} className={STATUS_COLOR[s.status]}>
                    {s.status}
                  </td>
                  <td style={{ padding: "6px 10px" }} className="text-dim">
                    {s.signal_type ?? "n/a"}
                  </td>
                  <td style={{ padding: "6px 10px" }}>{s.current_values.zscore?.toFixed(2) ?? "n/a"}</td>
                  <td style={{ padding: "6px 10px" }}>
                    {s.confidence !== null ? `${(s.confidence * 100).toFixed(0)}%` : "n/a"}
                  </td>
                  <td style={{ padding: "6px 10px" }} className="text-dim">
                    {new Date(s.updated_at).toLocaleString()}
                  </td>
                </tr>
                {expanded === s.id && (
                  <tr key={`${s.id}-detail`} style={{ borderBottom: "1px solid var(--border)" }}>
                    <td colSpan={6} style={{ padding: 12, background: "var(--bg)" }}>
                      <div style={{ display: "flex", flexDirection: "column", gap: 8, marginBottom: 8 }}>
                        <div className="text-dim" style={{ fontSize: 11 }}>
                          entry: {s.entry_condition} · exit: {s.exit_condition}
                        </div>
                        {s.risk_factors.length > 0 && (
                          <div className="text-red" style={{ fontSize: 11 }}>
                            {s.risk_factors.map((rf) => (
                              <div key={rf}>Risk: {rf}</div>
                            ))}
                          </div>
                        )}
                        <div style={{ display: "flex", gap: 8 }}>
                          <ExplainButton kind="signal" data={s} label="Explain signal" />
                          <ExplainButton kind="overlooked_risks" data={s} label="Overlooked risks" />
                        </div>
                      </div>
                      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 12 }}>
                        <StatResultCard title="Cointegration" stat={s.evidence.cointegration} />
                        <StatResultCard title="ADF Stationarity" stat={s.evidence.adf_on_spread} />
                        {s.evidence.half_life && (
                          <StatResultCard title="Half-Life" stat={s.evidence.half_life} />
                        )}
                      </div>
                    </td>
                  </tr>
                )}
              </Fragment>
            ))}
          </tbody>
        </table>
        {signals.length === 0 && (
          <div className="text-dim" style={{ padding: 12, fontSize: 12 }}>
            No signals yet — click &quot;Refresh signals&quot; to evaluate a universe.
          </div>
        )}
      </div>
    </div>
  );
}
