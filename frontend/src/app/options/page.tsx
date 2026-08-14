"use client";

import { useEffect, useMemo, useState } from "react";

import { TickerSearch } from "@/components/search/TickerSearch";
import { getOptionChain } from "@/lib/api";
import type { OptionChainResponse, OptionContractRead } from "@/types/api";

function fmt(v: number | null | undefined, digits = 2) {
  return v === null || v === undefined ? "—" : v.toFixed(digits);
}

export default function OptionsPage() {
  const [symbol, setSymbol] = useState("AAPL");
  const [data, setData] = useState<OptionChainResponse | null>(null);
  const [expiration, setExpiration] = useState<string>("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setLoading(true);
    setError(null);
    getOptionChain(symbol)
      .then((resp) => {
        setData(resp);
        setExpiration(resp.expirations[0] ?? "");
      })
      .catch((e: Error) => {
        setError(e.message);
        setData(null);
      })
      .finally(() => setLoading(false));
  }, [symbol]);

  const rows = useMemo(() => {
    if (!data) return [];
    const inExpiry = data.contracts.filter((c) => c.expiration === expiration);
    const strikes = Array.from(new Set(inExpiry.map((c) => c.strike))).sort((a, b) => a - b);
    return strikes.map((strike) => ({
      strike,
      call: inExpiry.find((c) => c.strike === strike && c.option_type === "call"),
      put: inExpiry.find((c) => c.strike === strike && c.option_type === "put"),
    }));
  }, [data, expiration]);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
        <h1 style={{ fontSize: 18, fontWeight: 600, margin: 0 }}>Options</h1>
        <div style={{ display: "flex", gap: 12, alignItems: "flex-end" }}>
          <div>
            <div className="text-dim" style={{ fontSize: 11, marginBottom: 2 }}>
              Symbol
            </div>
            <TickerSearch onSelect={setSymbol} />
          </div>
          <div>
            <div className="text-dim" style={{ fontSize: 11, marginBottom: 2 }}>
              Expiration
            </div>
            <select value={expiration} onChange={(e) => setExpiration(e.target.value)} style={{ minWidth: 140 }}>
              {(data?.expirations ?? []).map((exp) => (
                <option key={exp} value={exp}>
                  {exp}
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      <div className="panel text-dim" style={{ fontSize: 12 }}>
        {loading
          ? "Loading..."
          : data
            ? `${symbol} spot ${data.spot.toFixed(2)} · as of ${data.as_of} · risk-free rate ${(data.risk_free_rate * 100).toFixed(1)}% · mock provider`
            : ""}
      </div>

      {error && <div className="panel text-red">{error}</div>}

      {data && data.warnings.length > 0 && (
        <div className="panel text-red" style={{ fontSize: 12 }}>
          {data.warnings.map((w) => (
            <div key={w}>Warning: {w}</div>
          ))}
        </div>
      )}

      {data && (
        <div className="panel" style={{ padding: 0, overflowX: "auto" }}>
          <table className="mono" style={{ width: "100%", borderCollapse: "collapse", fontSize: 12 }}>
            <thead>
              <tr style={{ textAlign: "center", borderBottom: "1px solid var(--border)" }}>
                <th colSpan={5} style={{ padding: "8px 10px" }}>
                  Calls
                </th>
                <th style={{ padding: "8px 10px" }}>Strike</th>
                <th colSpan={5} style={{ padding: "8px 10px" }}>
                  Puts
                </th>
              </tr>
              <tr style={{ textAlign: "right", borderBottom: "1px solid var(--border)" }} className="text-dim">
                {["IV", "Delta", "Bid", "Ask", "OI"].map((h) => (
                  <th key={`c-${h}`} style={{ padding: "6px 10px", fontWeight: 600 }}>
                    {h}
                  </th>
                ))}
                <th style={{ padding: "6px 10px", textAlign: "center" }}></th>
                {["Bid", "Ask", "Delta", "IV", "OI"].map((h) => (
                  <th key={`p-${h}`} style={{ padding: "6px 10px", fontWeight: 600 }}>
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map(({ strike, call, put }) => {
                const atm = data && Math.abs(strike - data.spot) < (data.spot * 0.0125);
                return (
                  <tr
                    key={strike}
                    style={{
                      borderBottom: "1px solid var(--border)",
                      background: atm ? "var(--bg)" : "transparent",
                    }}
                  >
                    <CallCells contract={call} />
                    <td className="mono" style={{ padding: "6px 10px", textAlign: "center", fontWeight: 600 }}>
                      {strike.toFixed(2)}
                    </td>
                    <PutCells contract={put} />
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function ivCell(contract: OptionContractRead | undefined, key: string) {
  return (
    <td key={key} style={{ padding: "6px 10px", textAlign: "right" }}>
      {contract?.implied_volatility != null ? `${(contract.implied_volatility * 100).toFixed(1)}%` : "—"}
    </td>
  );
}

function CallCells({ contract }: { contract?: OptionContractRead }) {
  return (
    <>
      {ivCell(contract, "iv")}
      <td style={{ padding: "6px 10px", textAlign: "right" }}>{fmt(contract?.delta, 3)}</td>
      <td style={{ padding: "6px 10px", textAlign: "right" }}>{fmt(contract?.bid)}</td>
      <td style={{ padding: "6px 10px", textAlign: "right" }}>{fmt(contract?.ask)}</td>
      <td className="text-dim" style={{ padding: "6px 10px", textAlign: "right" }}>
        {contract?.open_interest ?? "—"}
      </td>
    </>
  );
}

function PutCells({ contract }: { contract?: OptionContractRead }) {
  return (
    <>
      <td style={{ padding: "6px 10px", textAlign: "right" }}>{fmt(contract?.bid)}</td>
      <td style={{ padding: "6px 10px", textAlign: "right" }}>{fmt(contract?.ask)}</td>
      <td style={{ padding: "6px 10px", textAlign: "right" }}>{fmt(contract?.delta, 3)}</td>
      {ivCell(contract, "iv")}
      <td className="text-dim" style={{ padding: "6px 10px", textAlign: "right" }}>
        {contract?.open_interest ?? "—"}
      </td>
    </>
  );
}
