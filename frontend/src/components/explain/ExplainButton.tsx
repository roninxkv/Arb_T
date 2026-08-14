"use client";

import { useState } from "react";

import { explain } from "@/lib/api";
import type { ExplainKind } from "@/types/api";

export function ExplainButton({ kind, data, label = "Explain" }: { kind: ExplainKind; data: object; label?: string }) {
  const [text, setText] = useState<string | null>(null);
  const [source, setSource] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  function run() {
    setLoading(true);
    setError(null);
    explain(kind, data as Record<string, unknown>)
      .then((resp) => {
        setText(resp.text);
        setSource(resp.source);
      })
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false));
  }

  return (
    <div>
      <button onClick={run} disabled={loading} style={{ fontSize: 11, padding: "3px 8px" }}>
        {loading ? "Explaining..." : label}
      </button>
      {error && (
        <div className="text-red" style={{ fontSize: 11, marginTop: 6 }}>
          {error}
        </div>
      )}
      {text && (
        <div className="panel" style={{ marginTop: 8, fontSize: 12 }}>
          <div className="text-dim" style={{ fontSize: 10, marginBottom: 4 }}>
            explanation source: {source}
          </div>
          {text}
        </div>
      )}
    </div>
  );
}
