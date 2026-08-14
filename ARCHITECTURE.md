# ARCHITECTURE.md

## 1. High-Level Shape

```
┌────────────────────┐        HTTP/JSON        ┌──────────────────────────┐
│  Next.js (TS/React) │ ───────────────────────▶│  FastAPI (Python)        │
│  frontend/          │◀─────────────────────── │  backend/                │
└────────────────────┘                          │  - analytics (pandas/    │
                                                  │    numpy/scipy/         │
                                                  │    statsmodels/sklearn) │
                                                  │  - data provider layer  │
                                                  │  - backtest engine      │
                                                  │  - signal engine        │
                                                  └──────────┬───────────────┘
                                                             │ SQL (SQLAlchemy)
                                                             ▼
                                                  ┌──────────────────────────┐
                                                  │  PostgreSQL              │
                                                  └──────────────────────────┘
```

Single user, single deployable pair (one frontend app, one backend app, one
database). No message queue, no cache layer, no microservices — add only
when a concrete bottleneck demonstrates the need.

A time-series Postgres extension (e.g. TimescaleDB) is **not** used in Phase
1. Revisit once bar-table row counts or query patterns actually justify it.

## 2. Repository Layout

```
/
├── PROJECT_SPEC.md
├── ARCHITECTURE.md
├── ROADMAP.md
├── CLAUDE.md
├── docs/
│   ├── strategies/
│   ├── statistics/
│   └── data/
├── docker-compose.yml          # postgres only
├── .env.example
├── backend/
│   ├── pyproject.toml
│   ├── requirements.txt
│   ├── alembic.ini
│   ├── alembic/
│   │   └── versions/
│   ├── app/
│   │   ├── main.py             # FastAPI app factory
│   │   ├── config.py           # env-driven settings
│   │   ├── db.py                # SQLAlchemy engine/session
│   │   ├── models/              # ORM models
│   │   │   ├── ticker.py
│   │   │   └── price_bar.py
│   │   ├── schemas/             # Pydantic request/response models
│   │   │   ├── ticker.py
│   │   │   └── price_bar.py
│   │   ├── api/
│   │   │   ├── deps.py
│   │   │   └── routes/
│   │   │       ├── health.py
│   │   │       ├── tickers.py
│   │   │       └── prices.py
│   │   ├── providers/            # data provider abstraction
│   │   │   ├── base.py
│   │   │   ├── registry.py
│   │   │   ├── mock_provider.py
│   │   │   └── alpaca_provider.py
│   │   ├── analytics/            # pure, reusable, unit-testable functions
│   │   │   └── __init__.py       # populated starting Phase 2
│   │   └── services/
│   │       └── price_ingest.py
│   └── tests/
│       ├── conftest.py
│       └── test_health.py
└── frontend/
    ├── package.json
    ├── tsconfig.json
    ├── next.config.mjs
    ├── src/
    │   ├── app/
    │   │   ├── layout.tsx
    │   │   ├── page.tsx           # Dashboard
    │   │   ├── scanner/page.tsx
    │   │   ├── pairs/page.tsx
    │   │   ├── stat-arb-lab/page.tsx
    │   │   ├── options/page.tsx
    │   │   ├── volatility/page.tsx
    │   │   ├── strategy-builder/page.tsx
    │   │   ├── backtests/page.tsx
    │   │   ├── signals/page.tsx
    │   │   ├── paper-portfolio/page.tsx
    │   │   ├── news/page.tsx
    │   │   ├── learn/page.tsx
    │   │   └── settings/page.tsx
    │   ├── components/
    │   │   ├── layout/AppShell.tsx
    │   │   ├── layout/NavSidebar.tsx
    │   │   ├── charts/PriceChart.tsx
    │   │   └── search/TickerSearch.tsx
    │   ├── lib/
    │   │   └── api.ts             # typed fetch client for backend
    │   └── types/
    │       └── api.ts
    └── public/
```

Phase 2 added `app/analytics/` (correlation, regression, spread, timeseries,
cointegration, types) plus `app/services/pair_analysis.py` and the Pairs
page. Phase 3 added `app/backtest/` (pure engine: types, engine, metrics),
`app/services/{scanner,signal_engine,backtest_service,universe}.py`,
`app/models/{watchlist,signal,backtest}.py`, routes
`api/routes/{universe,watchlists,scanner,signals,backtests}.py`, and the
Scanner/Signals/Backtests pages. Phase 4 added `app/analytics/{options,
vol_surface}.py` (Black-Scholes Greeks/IV; term structure/skew/regime/
dispersion), `app/services/{options_service,volatility_service}.py`,
routes `api/routes/{options,volatility}.py`, and the Options/Volatility
pages (options chain table + `components/charts/XYChart.tsx` for the
term-structure/skew plots, a small inline-SVG XY chart since
`lightweight-charts` is date-axis-only). Phase 5 added `app/strategies/`
(`types.py`: `OptionLeg`/`StockLeg`/`StrategyAnalysis`; `analysis.py`: the
general Black-Scholes-based payoff/Greeks/breakeven engine;
`templates.py`: the ten standard strategy constructors; `relative_value.py`:
delta-neutral/term-structure/skew/dispersion/pairs overlays),
`app/services/strategy_service.py`, `api/routes/strategies.py`, and the
Strategy Builder page. Phase 6 added `app/models/news.py` +
`app/services/news_service.py` (ingest/store/filter, deduplicated by URL)
plus `api/routes/news.py` and the News page; and the isolated AI
explanation layer `app/ai/` (`base.py`: the `Explainer` protocol;
`template_explainer.py`: the default, deterministic, no-API-key
implementation; `anthropic_explainer.py`: a stub mirroring
`AlpacaProvider`'s pattern) behind `api/routes/explain.py` and a reusable
`components/explain/ExplainButton.tsx` wired into the Pairs, Signals, and
Strategy Builder pages. Phase 7 added `app/paper/accounting.py` (pure
average-cost/realized-P&L fill accounting), `app/analytics/risk.py`
(exposure, concentration, beta, volatility, parametric VaR, drawdown,
neutrality checks), `app/models/paper.py` (`PaperAccount`/`PaperOrder`/
`PaperFill`/`PaperPosition`), `app/services/{paper_broker,risk_service}.py`,
routes `api/routes/{paper,risk}.py`, and the Paper Portfolio page (which
also hosts the risk dashboard section — there's no separate Risk nav item,
matching PROJECT_SPEC.md 6's nav list). Phase 8 (the roadmap's last
planned phase) added `app/analytics/{pca,kalman,basket}.py` (statistical
factor extraction/residualization, a from-scratch two-state Kalman filter
for a time-varying hedge ratio, and multi-instrument basket hedge
regression), `app/services/stat_arb_lab_service.py`, routes
`api/routes/stat_arb.py`, and filled in the Stat Arb Lab page (stubbed
since Phase 1, never built out until now). This tree isn't kept
byte-exact, see the actual `app/` and `src/` directories for the current
file list.

## 3. Backend Design Principles

- **Pure analytics functions** live in `app/analytics/`. They take/return
  plain data structures (numpy arrays, pandas Series/DataFrames, dataclasses)
  and have no DB or HTTP dependency, so they are trivially unit-testable.
- **Routes** are thin: parse request → call service/analytics → shape
  response. No business logic in route handlers.
- **Provider abstraction**: all market data access goes through a
  `MarketDataProvider` interface (`app/providers/base.py`). Concrete
  providers (Alpaca, Massive, Mock) implement it. Selection is via env var
  (`MARKET_DATA_PROVIDER=mock|alpaca`). Nothing else in the codebase imports
  a provider SDK directly.
- **Signals, backtests, strategies** are stored as structured rows so the
  frontend/AI layer never has to reconstruct "why" from scratch.

## 4. Data Provider Abstraction (interface sketch)

```python
class MarketDataProvider(Protocol):
    def get_historical_bars(self, symbol: str, start: date, end: date,
                             timeframe: Literal["1d", "1h", "1m"]) -> list[Bar]: ...
    def get_latest_quote(self, symbol: str) -> Quote | None: ...
    def search_symbols(self, query: str) -> list[SymbolInfo]: ...
    def get_option_chain(self, symbol: str, as_of: date | None = None,
                          expirations: list[date] | None = None) -> list[OptionContract]: ...
    # news/fundamentals/economic added when those phases arrive
```

Phase 1 ships `MockProvider` (deterministic synthetic data, used for
development/tests without API keys) and a minimal `AlpacaProvider` stub
wired to real endpoints but not required for the app to run. Phase 4 added
`get_option_chain` — `MockProvider`'s implementation synthesizes a
deterministic IV surface (smile + downside skew + mild term structure)
from the same per-symbol seed as its price bars, then prices contracts off
it via Black-Scholes (`app/analytics/options.py`) — still clearly
mock/synthetic data, not fetched from anywhere real.

## 5. Database Schema (Phase 1)

```sql
CREATE TABLE tickers (
    id            SERIAL PRIMARY KEY,
    symbol        TEXT NOT NULL UNIQUE,
    name          TEXT NOT NULL,
    asset_class   TEXT NOT NULL DEFAULT 'equity',   -- equity | etf | index
    exchange      TEXT,
    is_active     BOOLEAN NOT NULL DEFAULT TRUE,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE price_bars (
    id            BIGSERIAL PRIMARY KEY,
    ticker_id     INTEGER NOT NULL REFERENCES tickers(id) ON DELETE CASCADE,
    ts            TIMESTAMPTZ NOT NULL,        -- bar timestamp (UTC)
    timeframe     TEXT NOT NULL DEFAULT '1d',  -- 1d | 1h | 1m
    open          NUMERIC(18,6) NOT NULL,
    high          NUMERIC(18,6) NOT NULL,
    low           NUMERIC(18,6) NOT NULL,
    close         NUMERIC(18,6) NOT NULL,
    volume        BIGINT,
    source        TEXT NOT NULL DEFAULT 'mock',
    UNIQUE (ticker_id, ts, timeframe)
);
CREATE INDEX ix_price_bars_ticker_ts ON price_bars (ticker_id, ts);
```

Schema for options, news, paper trading, and risk is deferred to the phase
that implements it (see ROADMAP.md) so we don't design tables against
requirements we haven't built yet. Draft shapes for those live in
`docs/data/` when the relevant phase starts.

### Database Schema (Phase 3 additions)

`watchlists` / `watchlist_items` (custom symbol lists for the scanner),
`signals` (one row per tracked `(strategy, symbol_a, symbol_b)`, holding
its current state-machine status plus the full evidence — cointegration/
ADF/half-life `StatResult`s — that produced it as JSON), and `backtests`
(one row per completed run: params, metrics, equity curve, and trade log
as JSON, so the Backtests page can list past runs without recomputing
them). See `alembic/versions/0002_scanner_signals_backtests.py`. Flexible
fields use the portable SQLAlchemy `JSON` type rather than Postgres-only
`JSONB` — that also lets the test suite run against SQLite instead of
requiring a live Postgres (see `backend/tests/conftest.py`).

## 6. API Structure (Phase 1)

```
GET  /api/health                          -> {status: "ok"}
GET  /api/tickers/search?q=              -> SymbolInfo[]
GET  /api/tickers/{symbol}                -> Ticker
GET  /api/prices/{symbol}?timeframe=1d&start=&end= -> PriceBar[]
```

### API Structure (Phase 2/3 additions)

```
GET  /api/pairs/analyze?symbol_a=&symbol_b=&start=&end=&window=  -> PairAnalysisResponse

GET    /api/universe                              -> UniverseInfo (default symbols + sector groupings)
GET    /api/watchlists                            -> WatchlistRead[]
POST   /api/watchlists                            -> WatchlistRead
GET    /api/watchlists/{id}                       -> WatchlistRead
PUT    /api/watchlists/{id}                       -> WatchlistRead
DELETE /api/watchlists/{id}                        -> 204

GET  /api/scanner?symbols=|watchlist_id=&start=&end=&window= -> ScanResponse (ranked)

GET  /api/signals?status=                          -> SignalRead[]
POST /api/signals/refresh                          -> SignalRead[] (body: pairs | watchlist)

GET  /api/backtests                                -> BacktestSummary[]
POST /api/backtests                                -> BacktestRead (runs + persists)
GET  /api/backtests/{id}                           -> BacktestRead
```

### API Structure (Phase 4 additions)

```
GET  /api/options/chain?symbol=&as_of=&expiration=          -> OptionChainResponse (Greeks + IV per contract)

GET  /api/volatility/summary?symbol=&as_of=                 -> VolatilitySummaryResponse (IV vs RV, percentile/rank, regime)
GET  /api/volatility/term-structure?symbol=&as_of=          -> TermStructureResponse
GET  /api/volatility/skew?symbol=&expiration=&as_of=        -> SkewResponse
GET  /api/volatility/dispersion?index=&components=&weights= -> DispersionResponse (defaults to SPY vs mega-cap tech)
```

All computed on the fly from the provider's option chain — nothing options-
related is persisted (unlike signals/backtests), so there's no Phase 4
addition to the database schema.

### API Structure (Phase 5 additions)

```
GET  /api/strategies/catalog                       -> StrategyCatalogEntry[] (names, required params, descriptions)
POST /api/strategies/build                          -> StrategyAnalysisResponse (builds a named strategy + runs the full analysis)
```

Also computed on the fly (legs are priced from the live chain each call);
no Phase 5 addition to the database schema either.

### API Structure (Phase 6 additions)

```
GET  /api/news?symbols=|watchlist_id=|symbol_a=&symbol_b=&since=&limit= -> NewsArticleRead[] (ingests-on-read, deduplicated by URL)
POST /api/explain                                    -> ExplainResponse (body: {kind, data}; kind is one of
                                                          signal|stat_test|pair_breakdown|options_structure|news_summary|overlooked_risks)
```

### Database Schema (Phase 6 additions)

`news_articles`: one row per ingested article, deduplicated on `url`.
`tickers` is a JSON list (same portable-JSON approach as Phase 3's
`signals`/`backtests`). See
`alembic/versions/0003_news_articles.py`.

### API Structure (Phase 7 additions)

```
GET  /api/paper/portfolio?account=                    -> PortfolioSummaryResponse (cash, positions, exposure, P&L)
GET  /api/paper/orders?account=                        -> OrderRead[]
POST /api/paper/orders?account=                        -> OrderRead (places + attempts to fill immediately)
POST /api/paper/orders/{id}/cancel?account=             -> OrderRead (pending orders only)
POST /api/paper/orders/process-pending?account=         -> OrderRead[] (re-checks pending limit orders against the latest quote)

GET  /api/risk/dashboard?account=&benchmark=&lookback_days= -> RiskDashboardResponse
```

`account` defaults to `"default"` and is created on first use — there's no
account-management UI, just a name-keyed paper ledger.

### Database Schema (Phase 7 additions)

`paper_accounts` (`cash` is live, `initial_cash` fixed at creation so the
equity curve can be replayed from fills alone), `paper_orders`,
`paper_fills` (the append-only trade log the equity curve is reconstructed
from), `paper_positions` (avg-cost basis + realized P&L per symbol). See
`alembic/versions/0004_paper_trading.py`.

### API Structure (Phase 8 additions)

```
POST /api/stat-arb/pca                                -> PCAResponse (factor loadings + explained variance + factor time series)
POST /api/stat-arb/kalman-hedge                        -> KalmanResponse (alpha/beta/zscore time series for a pair)
POST /api/stat-arb/basket-hedge                        -> BasketHedgeResponse (multi-instrument hedge fit + resulting spread)
GET  /api/stat-arb/vol-relative-value?symbols=&as_of=  -> VolRelativeValueResponse (cross-sectional IV-vs-RV ranking)
```

Also computed on the fly, like Phase 4/5 — no Phase 8 addition to the
database schema.

All routes prefixed `/api`. Versioning (`/api/v1`) will be introduced only
if/when a breaking change requires it — not preemptively.

## 7. Frontend Structure (Phase 1)

Next.js App Router, one route per nav item (stubbed pages beyond Dashboard
in Phase 1). `lib/api.ts` is a small typed fetch wrapper around the backend;
no heavyweight data-fetching library is introduced until it's clearly
needed (React Query can be added in Phase 2+ once pages need caching/
polling of live signals).

Charting: start with `lightweight-charts` (TradingView's open-source
library) for price/candlestick charts — purpose-built for financial data and
much lighter than pulling in a general charting kit for this use case.

## 8. Configuration & Secrets

All credentials via environment variables (`.env`, never committed;
`.env.example` documents required keys). Backend reads config through a
single `app/config.py` (pydantic-settings). Frontend only ever talks to our
own backend — third-party API keys never reach the browser.

## 9. Testing Strategy

- Backend: `pytest`, analytics functions get deterministic fixture-based
  unit tests (`backend/tests/`), no network calls in unit tests (use
  `MockProvider`).
- Frontend: component/unit tests introduced when there is meaningful logic
  to test beyond static markup (not a Phase 1 priority given only stub
  pages exist).

## 10. What We Deliberately Are Not Doing Yet

- Auth beyond a placeholder (single local user).
- A real earnings-calendar/events data source — Phase 6's news is generic
  headline coverage, not an events calendar, so event/earnings vol in the
  Volatility Lab stays deferred rather than faking one.
- Options positions in the paper broker (it's equity-only) — so the risk
  dashboard has no Greeks exposure to report.
- Any real-money order routing (not planned; would require explicit, later,
  separate opt-in module).
