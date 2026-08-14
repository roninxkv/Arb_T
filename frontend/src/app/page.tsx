"use client";

import { useEffect, useState } from "react";

import { PriceChart } from "@/components/charts/PriceChart";
import { TickerSearch } from "@/components/search/TickerSearch";
import { getPrices } from "@/lib/api";
import type { PriceBar } from "@/types/api";

export default function DashboardPage() {
  const [symbol, setSymbol] = useState("AAPL");
  const [bars, setBars] = useState<PriceBar[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setLoading(true);
    setError(null);
    getPrices(symbol)
      .then(setBars)
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false));
  }, [symbol]);

  const last = bars.at(-1);
  const first = bars[0];
  const change = last && first ? last.close - first.open : null;
  const changePct = last && first ? (change! / first.open) * 100 : null;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <h1 style={{ fontSize: 18, fontWeight: 600, margin: 0 }}>Dashboard</h1>
        <TickerSearch onSelect={setSymbol} />
      </div>

      <div className="panel">
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "baseline",
            marginBottom: 12,
          }}
        >
          <div>
            <span className="mono" style={{ fontSize: 20, fontWeight: 600 }}>
              {symbol}
            </span>
            {last && (
              <span className="mono" style={{ marginLeft: 12, fontSize: 16 }}>
                {last.close.toFixed(2)}
              </span>
            )}
            {changePct !== null && (
              <span
                className={`mono ${changePct >= 0 ? "text-green" : "text-red"}`}
                style={{ marginLeft: 8, fontSize: 13 }}
              >
                {changePct >= 0 ? "+" : ""}
                {changePct.toFixed(2)}%
              </span>
            )}
          </div>
          <span className="text-dim" style={{ fontSize: 12 }}>
            {loading ? "Loading..." : `${bars.length} bars \u00b7 mock provider`}
          </span>
        </div>

        {error && <div className="text-red">{error}</div>}
        {!error && bars.length > 0 && <PriceChart bars={bars} />}
      </div>

      <div className="panel">
        <div className="text-dim" style={{ fontSize: 12, marginBottom: 8 }}>
          Phase 1 scaffold — statistical signals, market breadth, and index
          overview land in later phases (see ROADMAP.md).
        </div>
      </div>
    </div>
  );
}
