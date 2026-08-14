"""News ingestion + deterministic filtering. Fetches through the provider
abstraction and upserts into storage (deduplicated by URL), then maps
results to whatever the caller asked for — a watchlist, a pair, or a plain
symbol list (a stand-in for "macro" queries, e.g. SPY/QQQ). Route handlers
stay thin (ARCHITECTURE.md 3).

Mapping to open positions is deferred to Phase 7 (no positions model
exists yet).
"""

from __future__ import annotations

from datetime import date

from sqlalchemy.orm import Session

from app.models.news import NewsArticle as NewsArticleRow
from app.providers.base import MarketDataProvider

DEFAULT_LOOKBACK_DAYS = 14


def ingest_news(
    db: Session, provider: MarketDataProvider, symbols: list[str], since: date | None = None
) -> list[NewsArticleRow]:
    if not symbols:
        return []
    raw = provider.get_news(symbols, since=since)
    rows: list[NewsArticleRow] = []
    for article in raw:
        existing = db.query(NewsArticleRow).filter_by(url=article.url).one_or_none()
        if existing:
            rows.append(existing)
            continue
        row = NewsArticleRow(
            headline=article.headline,
            source=article.source,
            published_at=article.published_at,
            tickers=article.tickers,
            url=article.url,
            summary=article.summary,
            sentiment=article.sentiment,
        )
        db.add(row)
        rows.append(row)
    db.commit()
    for row in rows:
        db.refresh(row)
    return rows


def list_news(db: Session, symbols: list[str] | None = None, limit: int = 50) -> list[NewsArticleRow]:
    query = db.query(NewsArticleRow).order_by(NewsArticleRow.published_at.desc())
    rows = query.all()
    if symbols:
        wanted = {s.strip().upper() for s in symbols if s.strip()}
        rows = [r for r in rows if wanted & set(r.tickers)]
    return rows[:limit]
