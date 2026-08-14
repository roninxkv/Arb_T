"use client";

import { useEffect, useState } from "react";

import { ExplainButton } from "@/components/explain/ExplainButton";
import { TickerSearch } from "@/components/search/TickerSearch";
import { getNews, listWatchlists } from "@/lib/api";
import type { NewsArticleRead, Watchlist } from "@/types/api";

function sentimentLabel(s: number | null) {
  if (s === null) return { text: "n/a", cls: "text-dim" };
  if (s > 0.1) return { text: `+${s.toFixed(2)}`, cls: "text-green" };
  if (s < -0.1) return { text: s.toFixed(2), cls: "text-red" };
  return { text: s.toFixed(2), cls: "text-dim" };
}

export default function NewsPage() {
  const [watchlists, setWatchlists] = useState<Watchlist[]>([]);
  const [watchlistId, setWatchlistId] = useState<number | "">("");
  const [symbol, setSymbol] = useState<string>("");
  const [articles, setArticles] = useState<NewsArticleRead[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    listWatchlists().then(setWatchlists).catch(() => {});
  }, []);

  useEffect(() => {
    setLoading(true);
    setError(null);
    getNews({
      symbols: symbol || undefined,
      watchlistId: watchlistId || undefined,
      limit: 50,
    })
      .then(setArticles)
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false));
  }, [symbol, watchlistId]);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
        <h1 style={{ fontSize: 18, fontWeight: 600, margin: 0 }}>News</h1>
        <div style={{ display: "flex", gap: 12, alignItems: "flex-end" }}>
          <div>
            <div className="text-dim" style={{ fontSize: 11, marginBottom: 2 }}>
              Symbol
            </div>
            <TickerSearch
              onSelect={(s) => {
                setWatchlistId("");
                setSymbol(s);
              }}
            />
          </div>
          <div>
            <div className="text-dim" style={{ fontSize: 11, marginBottom: 2 }}>
              Watchlist
            </div>
            <select
              value={watchlistId}
              onChange={(e) => {
                setSymbol("");
                setWatchlistId(e.target.value ? Number(e.target.value) : "");
              }}
              style={{ minWidth: 160 }}
            >
              <option value="">Default macro universe</option>
              {watchlists.map((w) => (
                <option key={w.id} value={w.id}>
                  {w.name}
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      <div className="panel text-dim" style={{ fontSize: 12 }}>
        {loading ? "Loading..." : `${articles.length} article(s) · deterministic mock headlines, not real news`}
        {symbol && <span className="mono"> · {symbol}</span>}
      </div>

      {error && <div className="panel text-red">{error}</div>}

      <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
        {articles.map((a) => {
          const s = sentimentLabel(a.sentiment);
          return (
            <div key={a.id} className="panel" style={{ display: "flex", flexDirection: "column", gap: 6 }}>
              <div style={{ display: "flex", justifyContent: "space-between", gap: 12 }}>
                <div style={{ fontSize: 13, fontWeight: 600 }}>{a.headline}</div>
                <span className={`mono ${s.cls}`} style={{ fontSize: 12, flexShrink: 0 }}>
                  {s.text}
                </span>
              </div>
              <div className="text-dim" style={{ fontSize: 12 }}>
                {a.summary}
              </div>
              <div className="text-dim mono" style={{ fontSize: 11 }}>
                {new Date(a.published_at).toLocaleDateString()} · {a.tickers.join(", ")} · {a.source}
              </div>
            </div>
          );
        })}
        {articles.length === 0 && !loading && (
          <div className="panel text-dim" style={{ fontSize: 12 }}>
            No articles found for this filter.
          </div>
        )}
      </div>

      {articles.length > 0 && (
        <ExplainButton kind="news_summary" data={{ articles }} label="Summarize with AI" />
      )}
    </div>
  );
}
