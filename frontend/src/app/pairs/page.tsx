"use client";

import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";

import { LineChart } from "@/components/charts/LineChart";
import { ExplainButton } from "@/components/explain/ExplainButton";
import { StatResultCard } from "@/components/pairs/StatResultCard";
import { TickerSearch } from "@/components/search/TickerSearch";
import { analyzePair } from "@/lib/api";
import type { PairAnalysis, PricePoint } from "@/types/api";

function normalize(points: PricePoint[]) {
  const base = points[0]?.close;
  if (!base) return [];
  return points.map((p) => ({ ts: p.ts, value: (p.close / base) * 100 }));
}

export default function PairsPage() {
  return (
    <Suspense fallback={null}>
      <PairsPageInner />
    </Suspense>
  );
}

function PairsPageInner() {
  const searchParams = useSearchParams();
  const [symbolA, setSymbolA] = useState(searchParams.get("a") ?? "KO");
  const [symbolB, setSymbolB] = useState(searchParams.get("b") ?? "PEP");
  const [window_, setWindow] = useState(30);
  const [data, setData] = useState<PairAnalysis | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setLoading(true);
    setError(null);
    analyzePair(symbolA, symbolB, { window: window_ })
      .then(setData)
      .catch((e: Error) => {
        setError(e.message);
        setData(null);
      })
      .finally(() => setLoading(false));
  }, [symbolA, symbolB, window_]);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
        <h1 style={{ fontSize: 18, fontWeight: 600, margin: 0 }}>Pairs</h1>
        <div style={{ display: "flex", gap: 12, alignItems: "center" }}>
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

      <div className="panel">
        <span className="mono" style={{ fontSize: 16, fontWeight: 600 }}>
          {symbolA} / {symbolB}
        </span>
        <span className="text-dim" style={{ marginLeft: 12, fontSize: 12 }}>
          {loading ? "Loading..." : data ? `${data.prices_a.length} overlapping bars · mock provider` : ""}
        </span>
      </div>

      {error && <div className="panel text-red">{error}</div>}

      {data && !error && (
        <>
          <div className="panel">
            <div className="text-dim" style={{ fontSize: 12, marginBottom: 8 }}>
              Normalized price (rebased to 100 at start)
            </div>
            <LineChart
              series={[
                { name: data.symbol_a, color: "#3fbf7f", data: normalize(data.prices_a) },
                { name: data.symbol_b, color: "#e5534b", data: normalize(data.prices_b) },
              ]}
            />
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 12 }}>
            <StatResultCard title="Engle-Granger Cointegration" stat={data.cointegration} />
            <StatResultCard title="ADF Stationarity (spread)" stat={data.adf_on_spread} />
            <StatResultCard title="Mean-Reversion Half-Life" stat={data.half_life} />
          </div>

          <div className="panel">
            <div className="text-dim" style={{ fontSize: 12, marginBottom: 8 }}>
              Spread (hedge ratio {data.hedge_ratio.toFixed(4)}) — {data.symbol_a} - hedge_ratio *{" "}
              {data.symbol_b}
            </div>
            <LineChart series={[{ name: "spread", color: "#7b8cff", data: data.spread }]} />
          </div>

          <div className="panel">
            <div className="text-dim" style={{ fontSize: 12, marginBottom: 8 }}>
              Z-score of spread (window={data.window})
            </div>
            <LineChart
              series={[{ name: "zscore", color: "#e5c93f", data: data.zscore }]}
              referenceLines={[2, 0, -2]}
            />
          </div>

          <div className="panel">
            <div className="text-dim" style={{ fontSize: 12, marginBottom: 8 }}>
              Rolling correlation (window={data.window}) — full-sample correlation{" "}
              {data.correlation.toFixed(3)}
            </div>
            <LineChart series={[{ name: "correlation", color: "#3fbf7f", data: data.rolling_correlation }]} />
          </div>

          {data.warnings.length > 0 && (
            <div className="panel text-red" style={{ fontSize: 12 }}>
              {data.warnings.map((w) => (
                <div key={w}>Warning: {w}</div>
              ))}
            </div>
          )}

          <div className="panel" style={{ display: "flex", gap: 8 }}>
            <ExplainButton kind="pair_breakdown" data={data} label="Explain this pair" />
            <ExplainButton kind="overlooked_risks" data={data} label="Overlooked risks" />
          </div>
        </>
      )}
    </div>
  );
}
