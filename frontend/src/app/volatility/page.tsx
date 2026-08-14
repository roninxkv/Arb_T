"use client";

import { useEffect, useState } from "react";

import { XYChart } from "@/components/charts/XYChart";
import { StatResultCard } from "@/components/pairs/StatResultCard";
import { TickerSearch } from "@/components/search/TickerSearch";
import { getDispersion, getOptionChain, getSkew, getTermStructure, getVolatilitySummary } from "@/lib/api";
import type { DispersionResponse, SkewResponse, TermStructureResponse, VolatilitySummaryResponse } from "@/types/api";

export default function VolatilityPage() {
  const [symbol, setSymbol] = useState("AAPL");
  const [summary, setSummary] = useState<VolatilitySummaryResponse | null>(null);
  const [termStructure, setTermStructure] = useState<TermStructureResponse | null>(null);
  const [expirations, setExpirations] = useState<string[]>([]);
  const [expiration, setExpiration] = useState("");
  const [skewData, setSkewData] = useState<SkewResponse | null>(null);
  const [dispersion, setDispersion] = useState<DispersionResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setError(null);
    getVolatilitySummary(symbol).then(setSummary).catch((e: Error) => setError(e.message));
    getTermStructure(symbol).then(setTermStructure).catch((e: Error) => setError(e.message));
    getOptionChain(symbol)
      .then((chain) => {
        setExpirations(chain.expirations);
        setExpiration(chain.expirations[0] ?? "");
      })
      .catch(() => {});
  }, [symbol]);

  useEffect(() => {
    if (!expiration) return;
    getSkew(symbol, expiration).then(setSkewData).catch((e: Error) => setError(e.message));
  }, [symbol, expiration]);

  useEffect(() => {
    getDispersion().then(setDispersion).catch(() => {});
  }, []);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
        <h1 style={{ fontSize: 18, fontWeight: 600, margin: 0 }}>Volatility</h1>
        <div>
          <div className="text-dim" style={{ fontSize: 11, marginBottom: 2 }}>
            Symbol
          </div>
          <TickerSearch onSelect={setSymbol} />
        </div>
      </div>

      {error && <div className="panel text-red">{error}</div>}

      {summary && (
        <div className="panel">
          <div className="text-dim" style={{ fontSize: 12, marginBottom: 8 }}>
            {summary.symbol} as of {summary.as_of}
          </div>
          <div className="mono" style={{ display: "grid", gridTemplateColumns: "repeat(5, 1fr)", gap: 12 }}>
            <Stat label="ATM IV (near-term)" value={`${(summary.current_iv * 100).toFixed(1)}%`} />
            <Stat label="Realized Vol" value={`${(summary.current_rv * 100).toFixed(1)}%`} />
            <Stat label="IV − RV" value={`${(summary.iv_vs_rv.spread * 100).toFixed(1)}pp`} />
            <Stat label="IV Percentile" value={`${summary.iv_percentile.toFixed(0)}%`} />
            <Stat label="IV Rank" value={summary.iv_rank !== null ? `${summary.iv_rank.toFixed(0)}%` : "n/a"} />
          </div>
          {summary.warnings.length > 0 && (
            <div className="text-red" style={{ fontSize: 11, marginTop: 8 }}>
              {summary.warnings.map((w) => (
                <div key={w}>Warning: {w}</div>
              ))}
            </div>
          )}
        </div>
      )}

      {summary?.regime && <StatResultCard title="Realized Vol Regime" stat={summary.regime} />}

      {termStructure && (
        <div className="panel">
          <div className="text-dim" style={{ fontSize: 12, marginBottom: 8 }}>
            Term structure — ATM IV by time to expiry (years)
          </div>
          <XYChart
            points={termStructure.points}
            color="#3fbf7f"
            xLabel="years to expiry"
            yLabel="IV"
            fitLine={
              typeof termStructure.fit.result === "object" && termStructure.fit.result
                ? (termStructure.fit.result as { slope: number; intercept: number })
                : undefined
            }
          />
          <div className="text-dim" style={{ fontSize: 11, marginTop: 8 }}>
            {termStructure.fit.interpretation}
          </div>
        </div>
      )}

      <div className="panel">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
          <div className="text-dim" style={{ fontSize: 12 }}>
            Skew — IV by log-moneyness (ln(spot/strike); positive = downside/puts)
          </div>
          <select value={expiration} onChange={(e) => setExpiration(e.target.value)}>
            {expirations.map((exp) => (
              <option key={exp} value={exp}>
                {exp}
              </option>
            ))}
          </select>
        </div>
        {skewData && (
          <>
            <XYChart
              points={skewData.points}
              color="#e5c93f"
              xLabel="log-moneyness"
              yLabel="IV"
              fitLine={
                typeof skewData.fit.result === "object" && skewData.fit.result
                  ? (skewData.fit.result as { slope: number; intercept: number })
                  : undefined
              }
            />
            <div className="text-dim" style={{ fontSize: 11, marginTop: 8 }}>
              {skewData.fit.interpretation}
            </div>
          </>
        )}
      </div>

      {dispersion && (
        <StatResultCard
          title={`Dispersion — ${dispersion.index_symbol} vs ${dispersion.component_symbols.join("/")}`}
          stat={dispersion.fit}
        />
      )}

      <div className="panel text-dim" style={{ fontSize: 11 }}>
        Event/earnings vol isn&apos;t shown here — it needs a real earnings-calendar data
        source, which this project doesn&apos;t have yet (see the News phase). Showing a
        fabricated calendar would violate this project&apos;s never-fabricate-data rule.
      </div>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <div className="text-dim" style={{ fontSize: 11 }}>
        {label}
      </div>
      <div style={{ fontSize: 14, fontWeight: 600 }}>{value}</div>
    </div>
  );
}
