"use client";

import { useEffect, useState } from "react";

import { searchTickers } from "@/lib/api";
import type { SymbolInfo } from "@/types/api";

export function TickerSearch({ onSelect }: { onSelect: (symbol: string) => void }) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SymbolInfo[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (query.trim().length === 0) {
      setResults([]);
      return;
    }
    const handle = setTimeout(() => {
      searchTickers(query)
        .then((r) => {
          setResults(r);
          setError(null);
        })
        .catch((e: Error) => setError(e.message));
    }, 200);
    return () => clearTimeout(handle);
  }, [query]);

  return (
    <div style={{ position: "relative", maxWidth: 320 }}>
      <input
        placeholder="Search symbol or name..."
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        style={{ width: "100%" }}
      />
      {error && (
        <div className="text-red" style={{ marginTop: 6, fontSize: 12 }}>
          {error}
        </div>
      )}
      {results.length > 0 && (
        <div
          className="panel"
          style={{
            position: "absolute",
            top: "100%",
            left: 0,
            right: 0,
            marginTop: 4,
            zIndex: 10,
            padding: 4,
          }}
        >
          {results.map((r) => (
            <div
              key={r.symbol}
              onClick={() => {
                onSelect(r.symbol);
                setQuery("");
                setResults([]);
              }}
              style={{
                padding: "6px 8px",
                cursor: "pointer",
                borderRadius: 4,
                display: "flex",
                justifyContent: "space-between",
              }}
              onMouseEnter={(e) => (e.currentTarget.style.background = "var(--bg)")}
              onMouseLeave={(e) => (e.currentTarget.style.background = "transparent")}
            >
              <span className="mono">{r.symbol}</span>
              <span className="text-dim">{r.name}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
