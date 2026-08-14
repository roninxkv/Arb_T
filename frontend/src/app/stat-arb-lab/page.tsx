"use client";

import { useState } from "react";

import { LineChart } from "@/components/charts/LineChart";
import { StatResultCard } from "@/components/pairs/StatResultCard";
import { TickerSearch } from "@/components/search/TickerSearch";
import {
  getVolRelativeValue,
  runBasketHedge,
  runKalmanHedge,
  runPCA,
} from "@/lib/api";
import type {
  BasketHedgeResponse,
  KalmanResponse,
  PCAResponse,
  VolRelativeValueResponse,
} from "@/types/api";

function parseSymbols(s: string): string[] {
  return s
    .split(",")
    .map((x) => x.trim().toUpperCase())
    .filter(Boolean);
}

export default function StatArbLabPage() {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <h1 style={{ fontSize: 18, fontWeight: 600, margin: 0 }}>Stat Arb Lab</h1>
      <PCASection />
      <KalmanSection />
      <BasketSection />
      <VolRelativeValueSection />
    </div>
  );
}

function PCASection() {
  const [symbolsText, setSymbolsText] = useState("AAPL,MSFT,GOOGL,SPY,QQQ");
  const [result, setResult] = useState<PCAResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  function run() {
    setLoading(true);
    setError(null);
    runPCA({ symbols: parseSymbols(symbolsText) })
      .then(setResult)
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false));
  }

  return (
    <div className="panel" style={{ display: "flex", flexDirection: "column", gap: 12 }}>
      <div style={{ fontSize: 14, fontWeight: 600 }}>PCA — cross-sectional factors</div>
      <div style={{ display: "flex", gap: 8, alignItems: "flex-end" }}>
        <div style={{ flex: 1 }}>
          <div className="text-dim" style={{ fontSize: 11, marginBottom: 2 }}>
            Symbols (comma-separated)
          </div>
          <input value={symbolsText} onChange={(e) => setSymbolsText(e.target.value)} style={{ width: "100%" }} />
        </div>
        <button onClick={run} disabled={loading}>
          {loading ? "Running..." : "Run PCA"}
        </button>
      </div>
      {error && <div className="text-red" style={{ fontSize: 12 }}>{error}</div>}
      {result && (
        <>
          <div className="mono" style={{ display: "flex", gap: 16, fontSize: 12 }}>
            {result.explained_variance_ratio.map((v, i) => (
              <div key={i}>
                <span className="text-dim">PC{i + 1}: </span>
                {(v * 100).toFixed(1)}%
              </div>
            ))}
          </div>
          <div style={{ overflowX: "auto" }}>
            <table className="mono" style={{ borderCollapse: "collapse", fontSize: 12 }}>
              <thead>
                <tr style={{ borderBottom: "1px solid var(--border)" }}>
                  <th style={{ padding: "4px 8px", textAlign: "left" }}>Symbol</th>
                  {result.explained_variance_ratio.map((_, i) => (
                    <th key={i} style={{ padding: "4px 8px" }}>
                      PC{i + 1} loading
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {result.symbols.map((s) => (
                  <tr key={s} style={{ borderBottom: "1px solid var(--border)" }}>
                    <td style={{ padding: "4px 8px" }}>{s}</td>
                    {result.loadings[s].map((v, i) => (
                      <td key={i} style={{ padding: "4px 8px", textAlign: "right" }}>
                        {v.toFixed(3)}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {result.warnings.length > 0 && (
            <div className="text-red" style={{ fontSize: 11 }}>
              {result.warnings.map((w) => (
                <div key={w}>Warning: {w}</div>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}

function KalmanSection() {
  const [symbolA, setSymbolA] = useState("KO");
  const [symbolB, setSymbolB] = useState("PEP");
  const [result, setResult] = useState<KalmanResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  function run() {
    setLoading(true);
    setError(null);
    runKalmanHedge({ symbol_a: symbolA, symbol_b: symbolB })
      .then(setResult)
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false));
  }

  return (
    <div className="panel" style={{ display: "flex", flexDirection: "column", gap: 12 }}>
      <div style={{ fontSize: 14, fontWeight: 600 }}>Kalman filter — dynamic hedge ratio</div>
      <div style={{ display: "flex", gap: 12, alignItems: "flex-end" }}>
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
        <span className="mono text-dim" style={{ fontSize: 12 }}>
          {symbolA} / {symbolB}
        </span>
        <button onClick={run} disabled={loading}>
          {loading ? "Running..." : "Run Kalman"}
        </button>
      </div>
      {error && <div className="text-red" style={{ fontSize: 12 }}>{error}</div>}
      {result && (
        <>
          <div className="mono" style={{ fontSize: 12 }}>
            current beta {result.current_beta.toFixed(4)} · current zscore {result.current_zscore.toFixed(2)}
          </div>
          <div>
            <div className="text-dim" style={{ fontSize: 11, marginBottom: 4 }}>
              Dynamic hedge ratio (beta) over time
            </div>
            <LineChart series={[{ name: "beta", color: "#3fbf7f", data: result.points.map((p) => ({ ts: p.ts, value: p.beta })) }]} />
          </div>
          <div>
            <div className="text-dim" style={{ fontSize: 11, marginBottom: 4 }}>
              Innovation z-score
            </div>
            <LineChart
              series={[{ name: "zscore", color: "#e5c93f", data: result.points.map((p) => ({ ts: p.ts, value: p.zscore })) }]}
              referenceLines={[2, 0, -2]}
            />
          </div>
          <div className="text-dim" style={{ fontSize: 11 }}>
            {result.assumptions.map((a) => (
              <div key={a}>{a}</div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}

function BasketSection() {
  const [target, setTarget] = useState("AAPL");
  const [basketText, setBasketText] = useState("MSFT,GOOGL,SPY");
  const [result, setResult] = useState<BasketHedgeResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  function run() {
    setLoading(true);
    setError(null);
    runBasketHedge({ target_symbol: target, basket_symbols: parseSymbols(basketText) })
      .then(setResult)
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false));
  }

  return (
    <div className="panel" style={{ display: "flex", flexDirection: "column", gap: 12 }}>
      <div style={{ fontSize: 14, fontWeight: 600 }}>Basket hedge — cross-sectional regression</div>
      <div style={{ display: "flex", gap: 12, alignItems: "flex-end" }}>
        <div>
          <div className="text-dim" style={{ fontSize: 11, marginBottom: 2 }}>
            Target
          </div>
          <TickerSearch onSelect={setTarget} />
        </div>
        <div style={{ flex: 1 }}>
          <div className="text-dim" style={{ fontSize: 11, marginBottom: 2 }}>
            Basket (comma-separated)
          </div>
          <input value={basketText} onChange={(e) => setBasketText(e.target.value)} style={{ width: "100%" }} />
        </div>
        <span className="mono text-dim" style={{ fontSize: 12 }}>
          {target}
        </span>
        <button onClick={run} disabled={loading}>
          {loading ? "Running..." : "Run"}
        </button>
      </div>
      {error && <div className="text-red" style={{ fontSize: 12 }}>{error}</div>}
      {result && (
        <>
          <StatResultCard title="Basket hedge fit" stat={result.fit} />
          {result.spread_stationarity && (
            <StatResultCard title="Spread stationarity (ADF)" stat={result.spread_stationarity} />
          )}
          <div>
            <div className="text-dim" style={{ fontSize: 11, marginBottom: 4 }}>
              Basket spread
            </div>
            <LineChart series={[{ name: "spread", color: "#7b8cff", data: result.spread.map((p) => ({ ts: p.ts, value: p.value })) }]} />
          </div>
          {result.warnings.length > 0 && (
            <div className="text-red" style={{ fontSize: 11 }}>
              {result.warnings.map((w) => (
                <div key={w}>Warning: {w}</div>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}

function VolRelativeValueSection() {
  const [symbolsText, setSymbolsText] = useState("");
  const [result, setResult] = useState<VolRelativeValueResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  function run() {
    setLoading(true);
    setError(null);
    const symbols = parseSymbols(symbolsText);
    getVolRelativeValue({ symbols: symbols.length ? symbols.join(",") : undefined })
      .then(setResult)
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false));
  }

  return (
    <div className="panel" style={{ display: "flex", flexDirection: "column", gap: 12 }}>
      <div style={{ fontSize: 14, fontWeight: 600 }}>Volatility relative value — cross-sectional IV vs RV scan</div>
      <div style={{ display: "flex", gap: 8, alignItems: "flex-end" }}>
        <div style={{ flex: 1 }}>
          <div className="text-dim" style={{ fontSize: 11, marginBottom: 2 }}>
            Symbols (comma-separated, blank = default mock universe)
          </div>
          <input value={symbolsText} onChange={(e) => setSymbolsText(e.target.value)} style={{ width: "100%" }} />
        </div>
        <button onClick={run} disabled={loading}>
          {loading ? "Scanning..." : "Run scan"}
        </button>
      </div>
      {error && <div className="text-red" style={{ fontSize: 12 }}>{error}</div>}
      {result && (
        <div style={{ overflowX: "auto" }}>
          <table className="mono" style={{ width: "100%", borderCollapse: "collapse", fontSize: 12 }}>
            <thead>
              <tr style={{ textAlign: "left", borderBottom: "1px solid var(--border)" }}>
                {["Symbol", "IV", "RV", "IV - RV", "IV Percentile"].map((h) => (
                  <th key={h} style={{ padding: "6px 8px", fontWeight: 600 }}>
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {result.results.map((r) => (
                <tr key={r.symbol} style={{ borderBottom: "1px solid var(--border)" }}>
                  <td style={{ padding: "6px 8px" }}>{r.symbol}</td>
                  <td style={{ padding: "6px 8px" }}>{(r.current_iv * 100).toFixed(1)}%</td>
                  <td style={{ padding: "6px 8px" }}>{(r.current_rv * 100).toFixed(1)}%</td>
                  <td style={{ padding: "6px 8px" }} className={r.iv_minus_rv >= 0 ? "text-green" : "text-red"}>
                    {(r.iv_minus_rv * 100).toFixed(1)}pp
                  </td>
                  <td style={{ padding: "6px 8px" }}>{r.iv_percentile.toFixed(0)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="text-dim" style={{ fontSize: 11, marginTop: 8 }}>
            Ranked cheapest vol (lowest IV−RV, long-vol candidates) to richest (highest IV−RV, short-vol
            candidates).
          </div>
          {result.skipped.length > 0 && (
            <div className="text-red" style={{ fontSize: 11 }}>
              {result.skipped.map((s) => (
                <div key={s}>Skipped: {s}</div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
