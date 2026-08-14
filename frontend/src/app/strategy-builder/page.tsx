"use client";

import { useEffect, useMemo, useState } from "react";

import { XYChart } from "@/components/charts/XYChart";
import { ExplainButton } from "@/components/explain/ExplainButton";
import { TickerSearch } from "@/components/search/TickerSearch";
import { buildStrategy, getOptionChain, getStrategyCatalog } from "@/lib/api";
import type {
  OptionChainResponse,
  StrategyAnalysisResponse,
  StrategyBuildRequest,
  StrategyCatalogEntry,
  StrategyName,
} from "@/types/api";

function zoomedPayoff(result: StrategyAnalysisResponse): { x: number; y: number }[] {
  const strikes = result.legs.map((l) => l.strike).filter((s): s is number => s !== null);
  const anchors = [...strikes, ...result.breakevens];
  if (anchors.length === 0) return result.payoff_at_expiration.map((p) => ({ x: p.spot, y: p.pnl }));
  const lo = Math.min(...anchors) * 0.8;
  const hi = Math.max(...anchors) * 1.2;
  const zoomed = result.payoff_at_expiration.filter((p) => p.spot >= lo && p.spot <= hi);
  return (zoomed.length >= 2 ? zoomed : result.payoff_at_expiration).map((p) => ({ x: p.spot, y: p.pnl }));
}

function fmtMoney(v: number | null) {
  if (v === null) return "Unbounded";
  return v < 0 ? `-$${Math.abs(v).toFixed(2)}` : `$${v.toFixed(2)}`;
}

export default function StrategyBuilderPage() {
  const [symbol, setSymbol] = useState("AAPL");
  const [chain, setChain] = useState<OptionChainResponse | null>(null);
  const [catalog, setCatalog] = useState<StrategyCatalogEntry[]>([]);
  const [strategyName, setStrategyName] = useState<StrategyName>("vertical_spread");

  const [expiration, setExpiration] = useState("");
  const [nearExpiration, setNearExpiration] = useState("");
  const [farExpiration, setFarExpiration] = useState("");
  const [strikes, setStrikes] = useState<Record<string, number>>({});
  const [optionType, setOptionType] = useState<"call" | "put">("call");
  const [direction, setDirection] = useState<"long" | "short">("long");
  const [stockEntryPrice, setStockEntryPrice] = useState<number>(0);

  const [result, setResult] = useState<StrategyAnalysisResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const entry = useMemo(() => catalog.find((c) => c.name === strategyName), [catalog, strategyName]);

  useEffect(() => {
    getStrategyCatalog().then(setCatalog).catch(() => {});
  }, []);

  useEffect(() => {
    getOptionChain(symbol)
      .then((c) => {
        setChain(c);
        setExpiration(c.expirations[0] ?? "");
        setNearExpiration(c.expirations[0] ?? "");
        setFarExpiration(c.expirations[1] ?? c.expirations[0] ?? "");
        setStockEntryPrice(Math.round(c.spot * 100) / 100);
      })
      .catch((e: Error) => setError(e.message));
  }, [symbol]);

  useEffect(() => {
    if (!chain || !entry) return;
    // the mock provider uses the same strike grid across every expiration,
    // so we don't need to filter by expiration here — just snap defaults
    // to strikes that actually exist on the chain.
    const available = Array.from(new Set(chain.contracts.map((c) => c.strike))).sort((a, b) => a - b);
    if (available.length === 0) return;
    let atmIndex = 0;
    let best = Infinity;
    available.forEach((s, i) => {
      const d = Math.abs(s - chain.spot);
      if (d < best) {
        best = d;
        atmIndex = i;
      }
    });
    const defaults: Record<string, number> = {};
    const n = entry.required_strikes.length;
    entry.required_strikes.forEach((name, i) => {
      const offsetSteps = Math.round((i - (n - 1) / 2) * 2);
      const idx = Math.min(available.length - 1, Math.max(0, atmIndex + offsetSteps));
      defaults[name] = available[idx];
    });
    setStrikes(defaults);
  }, [chain, entry]);

  function run() {
    if (!entry) return;
    setLoading(true);
    setError(null);
    const body: StrategyBuildRequest = {
      symbol,
      strategy: strategyName,
      strikes,
      shares: 100,
    };
    if (entry.needs_two_expirations) {
      body.near_expiration = nearExpiration;
      body.far_expiration = farExpiration;
    } else {
      body.expiration = expiration;
    }
    if (entry.needs_option_type) body.option_type = optionType;
    if (entry.needs_direction) body.direction = direction;
    if (entry.needs_stock_entry_price) body.stock_entry_price = stockEntryPrice;

    buildStrategy(body)
      .then(setResult)
      .catch((e: Error) => {
        setError(e.message);
        setResult(null);
      })
      .finally(() => setLoading(false));
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <h1 style={{ fontSize: 18, fontWeight: 600, margin: 0 }}>Strategy Builder</h1>

      <div className="panel" style={{ display: "flex", flexDirection: "column", gap: 12 }}>
        <div style={{ display: "flex", gap: 16, flexWrap: "wrap", alignItems: "flex-end" }}>
          <div>
            <div className="text-dim" style={{ fontSize: 11, marginBottom: 2 }}>
              Symbol
            </div>
            <TickerSearch onSelect={setSymbol} />
          </div>
          <div>
            <div className="text-dim" style={{ fontSize: 11, marginBottom: 2 }}>
              Strategy
            </div>
            <select value={strategyName} onChange={(e) => setStrategyName(e.target.value as StrategyName)} style={{ minWidth: 180 }}>
              {catalog.map((c) => (
                <option key={c.name} value={c.name}>
                  {c.name.replace(/_/g, " ")}
                </option>
              ))}
            </select>
          </div>

          {entry?.needs_two_expirations ? (
            <>
              <Field label="Near expiration">
                <select value={nearExpiration} onChange={(e) => setNearExpiration(e.target.value)}>
                  {(chain?.expirations ?? []).map((exp) => (
                    <option key={exp} value={exp}>
                      {exp}
                    </option>
                  ))}
                </select>
              </Field>
              <Field label="Far expiration">
                <select value={farExpiration} onChange={(e) => setFarExpiration(e.target.value)}>
                  {(chain?.expirations ?? []).map((exp) => (
                    <option key={exp} value={exp}>
                      {exp}
                    </option>
                  ))}
                </select>
              </Field>
            </>
          ) : (
            <Field label="Expiration">
              <select value={expiration} onChange={(e) => setExpiration(e.target.value)}>
                {(chain?.expirations ?? []).map((exp) => (
                  <option key={exp} value={exp}>
                    {exp}
                  </option>
                ))}
              </select>
            </Field>
          )}

          {entry?.needs_option_type && (
            <Field label="Option type">
              <select value={optionType} onChange={(e) => setOptionType(e.target.value as "call" | "put")}>
                <option value="call">call</option>
                <option value="put">put</option>
              </select>
            </Field>
          )}

          {entry?.needs_direction && (
            <Field label="Direction">
              <select value={direction} onChange={(e) => setDirection(e.target.value as "long" | "short")}>
                <option value="long">long</option>
                <option value="short">short</option>
              </select>
            </Field>
          )}

          {entry?.needs_stock_entry_price && (
            <Field label="Stock entry price">
              <input
                type="number"
                value={stockEntryPrice}
                onChange={(e) => setStockEntryPrice(Number(e.target.value))}
                style={{ width: 90 }}
              />
            </Field>
          )}
        </div>

        <div style={{ display: "flex", gap: 12, flexWrap: "wrap", alignItems: "flex-end" }}>
          {entry?.required_strikes.map((name) => (
            <Field key={name} label={name.replace(/_/g, " ")}>
              <input
                type="number"
                list="available-strikes"
                value={strikes[name] ?? ""}
                onChange={(e) => setStrikes((s) => ({ ...s, [name]: Number(e.target.value) }))}
                style={{ width: 90 }}
              />
            </Field>
          ))}
          <button onClick={run} disabled={loading || !chain}>
            {loading ? "Building..." : "Build strategy"}
          </button>
        </div>

        {entry && (
          <div className="text-dim" style={{ fontSize: 11 }}>
            {entry.description}
          </div>
        )}
        {chain && (
          <div className="text-dim mono" style={{ fontSize: 11 }}>
            {symbol} spot {chain.spot.toFixed(2)} · mock provider
          </div>
        )}
        <datalist id="available-strikes">
          {Array.from(new Set((chain?.contracts ?? []).map((c) => c.strike)))
            .sort((a, b) => a - b)
            .map((s) => (
              <option key={s} value={s} />
            ))}
        </datalist>
      </div>

      {error && <div className="panel text-red">{error}</div>}

      {result && (
        <>
          <div className="panel">
            <div className="text-dim" style={{ fontSize: 12, marginBottom: 8 }}>
              {result.strategy.replace(/_/g, " ")} · {result.strategy_type?.replace(/_/g, " ")} · payoff view at{" "}
              {result.expiration_view}
            </div>
            <div className="mono" style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 12 }}>
              <Stat label={result.net_cost >= 0 ? "Net Debit" : "Net Credit"} value={fmtMoney(Math.abs(result.net_cost))} />
              <Stat label="Max Profit" value={fmtMoney(result.max_profit)} />
              <Stat label="Max Loss" value={fmtMoney(result.max_loss)} />
              <Stat label="Breakevens" value={result.breakevens.map((b) => b.toFixed(2)).join(", ") || "none"} />
            </div>
            {result.warnings.length > 0 && (
              <div className="text-red" style={{ fontSize: 11, marginTop: 8 }}>
                {result.warnings.map((w) => (
                  <div key={w}>Warning: {w}</div>
                ))}
              </div>
            )}
          </div>

          <div className="panel">
            <div className="text-dim" style={{ fontSize: 12, marginBottom: 8 }}>
              Legs
            </div>
            <table className="mono" style={{ width: "100%", borderCollapse: "collapse", fontSize: 12 }}>
              <thead>
                <tr style={{ textAlign: "left", borderBottom: "1px solid var(--border)" }}>
                  {["Kind", "Direction", "Strike", "Expiration", "Qty", "Entry Price", "IV"].map((h) => (
                    <th key={h} style={{ padding: "6px 8px", fontWeight: 600 }}>
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {result.legs.map((leg, i) => (
                  <tr key={i} style={{ borderBottom: "1px solid var(--border)" }}>
                    <td style={{ padding: "6px 8px" }}>{leg.kind === "option" ? leg.option_type : "stock"}</td>
                    <td style={{ padding: "6px 8px" }} className={leg.direction === "long" ? "text-green" : "text-red"}>
                      {leg.direction}
                    </td>
                    <td style={{ padding: "6px 8px" }}>{leg.strike?.toFixed(2) ?? "—"}</td>
                    <td style={{ padding: "6px 8px" }} className="text-dim">
                      {leg.expiration ?? "—"}
                    </td>
                    <td style={{ padding: "6px 8px" }}>{leg.quantity}</td>
                    <td style={{ padding: "6px 8px" }}>{leg.entry_price.toFixed(2)}</td>
                    <td style={{ padding: "6px 8px" }}>{leg.entry_iv !== null ? `${(leg.entry_iv * 100).toFixed(1)}%` : "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="panel">
            <div className="text-dim" style={{ fontSize: 12, marginBottom: 8 }}>
              Payoff at {result.expiration_view}
            </div>
            <XYChart
              points={zoomedPayoff(result)}
              color="#3fbf7f"
              xLabel="underlying price"
              yLabel="P&L ($)"
              hLines={[0]}
              vLines={result.breakevens}
            />
          </div>

          <div className="panel">
            <div className="text-dim" style={{ fontSize: 12, marginBottom: 8 }}>
              Portfolio Greeks (dollar terms)
            </div>
            <div className="mono" style={{ display: "grid", gridTemplateColumns: "repeat(5, 1fr)", gap: 12 }}>
              <Stat label="Delta" value={result.greeks.delta.toFixed(2)} />
              <Stat label="Gamma" value={result.greeks.gamma.toFixed(2)} />
              <Stat label="Theta / day" value={result.greeks.theta.toFixed(2)} />
              <Stat label="Vega" value={result.greeks.vega.toFixed(2)} />
              <Stat label="Rho" value={result.greeks.rho.toFixed(2)} />
            </div>
          </div>

          <div className="panel text-dim" style={{ fontSize: 11 }}>
            {result.assumptions.map((a) => (
              <div key={a}>{a}</div>
            ))}
          </div>

          <div className="panel" style={{ display: "flex", gap: 8 }}>
            <ExplainButton kind="options_structure" data={result} label="Explain this structure" />
            <ExplainButton kind="overlooked_risks" data={result} label="Overlooked risks" />
          </div>
        </>
      )}
    </div>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div>
      <div className="text-dim" style={{ fontSize: 11, marginBottom: 2 }}>
        {label}
      </div>
      {children}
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
