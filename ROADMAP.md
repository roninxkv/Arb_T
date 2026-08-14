# ROADMAP.md

Each phase should ship in small, reviewable steps. Do not begin a phase
until the prior one is working and explicitly approved. Update this file's
checkboxes as work completes.

## Phase 1 — Foundation (this session)
- [x] PROJECT_SPEC.md, ARCHITECTURE.md, ROADMAP.md, CLAUDE.md
- [x] Repo scaffold: backend (FastAPI) + frontend (Next.js/TS)
- [x] Postgres schema: `tickers`, `price_bars`
- [x] Provider abstraction + `MockProvider` (deterministic synthetic data)
- [x] API: health, ticker search, historical prices
- [x] Dashboard page: ticker search + simple price chart
- [x] Basic unit tests (backend health + mock provider)

## Phase 2 — Statistics Library
- [x] `app/analytics/`: correlation (+ rolling), covariance, beta,
      linear/rolling regression, residual analysis, spread construction,
      z-scores, MA/EMA, std-dev, realized volatility
- [x] Cointegration (Engle-Granger), ADF/stationarity testing
- [x] Mean reversion half-life, hedge ratios (static + rolling)
- [x] Standard `StatResult` shape: result/interpretation/stats/significance/
      warnings/assumptions
- [x] Pairs analysis page (single hardcoded/selected pair) wired to the
      above
- [x] Unit tests for every function against known/synthetic inputs

## Phase 3 — Scanner, Signals, Backtesting
- [x] Universe selection (index constituents, sector ETFs, custom watchlist)
- [x] Pair scanner: correlation/cointegration/hedge ratio/spread/z-score/
      half-life/ADF/rolling stability/divergence, ranked
- [x] Signal model + engine (`watching → candidate → triggered → open →
      closed/invalidated`), always evidence-attached
- [x] Backtesting engine: entry/exit rules, sizing, stops, costs/slippage,
      no look-ahead; standard performance metrics + equity/drawdown charts
- [x] Backtests page, Signals page

## Phase 4 — Options & Volatility
- [x] Options data model + provider support (chain, OI, volume, bid/ask)
- [x] Greeks, IV, moneyness, intrinsic/extrinsic, breakeven
- [x] IV percentile/rank, IV vs RV
- [x] Volatility Lab: term structure, skew/smile, regimes, dispersion
      (event/earnings vol deferred — needs a real earnings-calendar data
      source, see Phase 6 News; not faked per CLAUDE.md's never-fabricate
      rule)
- [x] Options + Volatility pages

## Phase 5 — Derivative Strategy Builder
- [x] Strategy construction (verticals, calendars, diagonals, straddles/
      strangles, butterflies, iron condors, collars, covered calls, CSPs)
- [x] Relative-value overlays (vol arb, dispersion, pairs+options, relative
      IV, term-structure/skew trades, delta-neutral)
- [x] Per-strategy: legs, net debit/credit, max P/L, breakevens, Greeks,
      P&L graph, scenario analysis
- [x] Strategy Builder page

## Phase 6 — News & AI Explanations
- [x] News provider abstraction + deterministic storage/filtering, mapped
      to watchlist/pairs/macro events (positions mapping deferred to
      Phase 7 — no positions model exists yet)
- [x] News page
- [x] Isolated AI explanation layer (structured-data-in, text-out only;
      never invents numbers) wired to signals/tests/pairs/options/news

## Phase 7 — Paper Trading & Risk
- [x] Paper broker: positions/orders/fills/cash, P&L (equities only — no
      options positions, see Risk dashboard note below)
- [x] Paper Portfolio page
- [x] Risk dashboard: gross/net/beta/vol/concentration/VaR (methodology
      documented: parametric/delta-normal)/drawdown/neutrality checks.
      Correlation is used internally (portfolio vol via the pairwise
      covariance matrix) rather than surfaced as its own panel. Greeks
      exposure is reported as unavailable, not guessed — the paper broker
      is equity-only, so there's nothing to compute Greeks from.

## Phase 8 — Advanced Stat Arb
- [x] PCA, Kalman filter hedge ratios, basket/cross-sectional models,
      volatility relative value — all four landed in the long-stubbed Stat
      Arb Lab page

## Explicitly Deferred / Not Yet Scoped
- Additional asset classes (futures, Treasuries, FX, crypto)
- Live/real-money trading (separate, later, explicit opt-in module)
- Multi-user/auth beyond a single local user
