"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { getUniverse, listWatchlists, scanPairs } from "@/lib/api";
import type { PairScanResult, ScanResponse, UniverseInfo, Watchlist } from "@/types/api";

export default function ScannerPage() {
  const [universeInfo, setUniverseInfo] = useState<UniverseInfo | null>(null);
  const [watchlists, setWatchlists] = useState<Watchlist[]>([]);
  const [watchlistId, setWatchlistId] = useState<number | "">("");
  const [window_, setWindow] = useState(30);
  const [data, setData] = useState<ScanResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    getUniverse().then(setUniverseInfo).catch(() => {});
    listWatchlists().then(setWatchlists).catch(() => {});
  }, []);

  function runScan() {
    setLoading(true);
    setError(null);
    scanPairs({ watchlistId: watchlistId || undefined, window: window_ })
      .then(setData)
      .catch((e: Error) => {
        setError(e.message);
        setData(null);
      })
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    runScan();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [watchlistId, window_]);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
        <h1 style={{ fontSize: 18, fontWeight: 600, margin: 0 }}>Scanner</h1>
        <div style={{ display: "flex", gap: 12, alignItems: "flex-end" }}>
          <div>
            <div className="text-dim" style={{ fontSize: 11, marginBottom: 2 }}>
              Universe
            </div>
            <select
              value={watchlistId}
              onChange={(e) => setWatchlistId(e.target.value ? Number(e.target.value) : "")}
              style={{ minWidth: 180 }}
            >
              <option value="">Default mock universe</option>
              {watchlists.map((w) => (
                <option key={w.id} value={w.id}>
                  {w.name} ({w.symbols.length})
                </option>
              ))}
            </select>
          </div>
          <div>
            <div className="text-dim" style={{ fontSize: 11, marginBottom: 2 }}>
              Window
            </div>
            <input
              type="number"
              min={3}
              max={250}
              value={window_}
              onChange={(e) => setWindow(Number(e.target.value))}
              style={{ width: 70 }}
            />
          </div>
        </div>
      </div>

      <div className="panel text-dim" style={{ fontSize: 12 }}>
        {loading
          ? "Scanning..."
          : data
            ? `${data.results.length} pairs across ${data.universe.length} symbols · window=${data.window} · mock provider`
            : ""}
        {universeInfo && !watchlistId && (
          <span style={{ marginLeft: 8 }}>
            (sectors: {Object.keys(universeInfo.sectors).join(", ")})
          </span>
        )}
      </div>

      {error && <div className="panel text-red">{error}</div>}

      {data && data.skipped.length > 0 && (
        <div className="panel text-red" style={{ fontSize: 12 }}>
          {data.skipped.map((s) => (
            <div key={s}>Skipped: {s}</div>
          ))}
        </div>
      )}

      {data && (
        <div className="panel" style={{ padding: 0, overflowX: "auto" }}>
          <table className="mono" style={{ width: "100%", borderCollapse: "collapse", fontSize: 12 }}>
            <thead>
              <tr style={{ textAlign: "left", borderBottom: "1px solid var(--border)" }}>
                {["Pair", "Cointegrated", "Coint. p", "Correlation", "Hedge Ratio", "Z-score", "Max |Z|", "Half-life"].map(
                  (h) => (
                    <th key={h} style={{ padding: "8px 10px", fontWeight: 600 }}>
                      {h}
                    </th>
                  )
                )}
              </tr>
            </thead>
            <tbody>
              {data.results.map((r) => (
                <ScanRow key={`${r.symbol_a}-${r.symbol_b}`} r={r} />
              ))}
            </tbody>
          </table>
          {data.results.length === 0 && (
            <div className="text-dim" style={{ padding: 12, fontSize: 12 }}>
              No pairs to show.
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function ScanRow({ r }: { r: PairScanResult }) {
  return (
    <tr style={{ borderBottom: "1px solid var(--border)" }}>
      <td style={{ padding: "6px 10px" }}>
        <Link href={`/pairs?a=${r.symbol_a}&b=${r.symbol_b}`}>
          {r.symbol_a}/{r.symbol_b}
        </Link>
      </td>
      <td style={{ padding: "6px 10px" }} className={r.is_cointegrated ? "text-green" : "text-red"}>
        {r.is_cointegrated ? "Yes" : "No"}
      </td>
      <td style={{ padding: "6px 10px" }}>{r.cointegration_p_value.toFixed(4)}</td>
      <td style={{ padding: "6px 10px" }}>{r.correlation.toFixed(3)}</td>
      <td style={{ padding: "6px 10px" }}>{r.hedge_ratio.toFixed(3)}</td>
      <td style={{ padding: "6px 10px" }}>{r.current_zscore.toFixed(2)}</td>
      <td style={{ padding: "6px 10px" }}>{r.max_abs_zscore.toFixed(2)}</td>
      <td style={{ padding: "6px 10px" }}>{r.half_life !== null ? r.half_life.toFixed(1) : "n/a"}</td>
    </tr>
  );
}
