# PROJECT_SPEC.md

## 1. Purpose

A personal, single-user **quantitative trading research workstation** focused on
statistical arbitrage, relative value, derivatives, and volatility analysis.

This is an **educational / research / backtesting / paper-trading** tool.
It never places real-money trades. A live trading module may be added far
later, explicitly, and disabled by default.

## 2. Core Goals

1. Discover statistical arbitrage opportunities.
2. Explain *why* a potential trade exists (never a bare signal).
3. Analyze relationships between securities (correlation, cointegration, etc).
4. Construct equity & derivative relative value strategies.
5. Backtest strategies with realistic costs and no look-ahead bias.
6. Monitor signals against current market data.
7. Surface relevant market news/events tied to positions and watchlists.
8. Paper trade strategies (no real money).
9. Track performance and risk (exposure, Greeks, drawdown, neutrality).
10. Teach the quantitative reasoning behind every tool ("Learn" panels).

The product should feel like an institutional research desk tool, not a
consumer stock-picking app.

## 3. Non-Goals (initially)

- No live/real-money order routing.
- No microservices, Kafka, Kubernetes, Redis unless a real need emerges.
- No multi-user/auth complexity beyond a single local user until needed.
- No attempt to cover every asset class on day one (start with US equities/ETFs,
  add options, then futures/FX/crypto later if ever).

## 4. Users

Single user (the developer). No multi-tenancy required for now. Auth can be a
simple local API key / session, not a full identity system.

## 5. Functional Scope by Domain

### 5.1 Data Layer
- Provider-agnostic market data abstraction (see ARCHITECTURE.md).
- Distinguishes: historical, delayed, real-time; quotes, trades, OHLC bars,
  options data, news, fundamentals, economic data.
- Credentials only via environment variables, never committed.

### 5.2 Statistical Arbitrage Lab
Reusable, independently-testable analytics functions (not embedded in UI):
correlation (rolling too), covariance, beta, linear/rolling regression,
residual analysis, spread construction, z-scores, moving averages/EMA,
std-dev & realized volatility, cointegration (Engle-Granger), ADF /
stationarity testing, mean reversion & half-life, hedge ratios (static,
rolling, Kalman), PCA, cross-sectional normalization, percentile ranks,
momentum, pairs/basket construction, sector-neutral & market-neutral
portfolio construction.

Every statistical test returns a structured result:
`result, interpretation, statistics, significance, warnings, assumptions`.

Correlation alone is never sufficient to call something a valid stat-arb
opportunity — cointegration/stationarity evidence is required.

### 5.3 Pair Scanner
Universe selection (S&P 500, Nasdaq 100, sector ETFs, custom watchlist) →
compute correlation, cointegration, hedge ratio, spread, current/historical
z-score, half-life, ADF stat/p-value, rolling stability, historical
convergence behavior, max historical divergence, estimated txn costs,
backtested Sharpe, max drawdown → rank.

### 5.4 Pair Analysis Page
Normalized price chart, price ratio, spread, z-score, rolling correlation,
hedge ratio, cointegration/stationarity tests, historical signals, backtest
results, relevant news, risk factors, and a plain-language explanation of
why the relationship may or may not be genuinely mean-reverting.

### 5.5 Derivatives Lab
Options chain; Greeks (delta, gamma, theta, vega, rho); implied vs realized
vol; moneyness; intrinsic/extrinsic value; breakeven; IV percentile/rank;
skew and term structure.

### 5.6 Volatility Lab
IV vs RV, term structure, skew/smile, historical vol regimes, event/earnings
vol, dispersion analysis.

### 5.7 Derivative Strategy Builder
Construct & analyze: long call/put, covered call, cash-secured put, verticals,
calendars, diagonals, straddles/strangles, butterflies, iron condors, collars,
plus relative-value overlays (vol arb, dispersion, pairs+options overlay,
relative IV, term-structure trades, skew trades, delta-neutral strategies).

For each strategy: legs, entry prices, net debit/credit, max profit/loss,
breakevens, Greeks, P&L graph, scenario analysis, vol exposure, theta
exposure. The system must clearly distinguish true arbitrage, statistical
arbitrage, relative value, directional speculation, volatility speculation,
and hedging — and never claim arbitrage merely because prices differ.

### 5.8 Backtesting Engine
Configurable entry/exit rules, position sizing, stop loss/take profit, max
holding period, transaction costs, slippage, commissions, rebalance
frequency. No look-ahead bias; survivorship bias minimized where feasible.
Outputs: total/annualized return, volatility, Sharpe, Sortino, max drawdown,
Calmar, win rate, profit factor, avg/median trade, turnover, exposure, trade
count, equity curve, drawdown chart. For stat-arb: spread convergence rate,
avg holding period, entry/exit z-scores.

### 5.9 Signal Engine
Standard `Signal` model: strategy, symbols, timestamp, signal_type,
signal_strength, confidence, entry_condition, exit_condition, current_values,
historical_context, risk_factors, status
(`watching|candidate|triggered|open|closed|invalidated`). No signal is ever
shown without its supporting evidence.

### 5.10 Market Dashboard
Major indices (S&P 500, Nasdaq, Russell 2000), VIX, Treasury yields (if
available), sector ETFs; daily returns, volatility, breadth, correlation
regime, movers, active signals.

### 5.11 News System
Provider-agnostic news ingestion; stored with headline, source, timestamp,
tickers, URL, summary, sentiment (if available). Deterministic filtering and
mapping to positions/watchlist/pairs/macro events first — never blast every
article to an LLM.

### 5.12 AI Analysis (optional, isolated)
Buttons: explain signal / stat test / pair breakdown / news summary /
options structure / overlooked risks. The AI receives **already-computed**
structured results (never raw bulk market data) and must never invent
prices or statistics; unavailable data is shown as unavailable, not guessed.

### 5.13 Paper Trading
Simulated broker: positions, orders, fills, cash, gross/net/sector/beta
exposure, realized/unrealized P&L. Clearly separated from research signals.
Real trading disabled by default, always.

### 5.14 Risk Dashboard
Gross/net exposure, beta, portfolio vol, correlations, sector/name
concentration, option Greeks, VaR (methodology stated if implemented), max
& current drawdown, and neutrality checks (dollar/beta/sector/market
neutral) for pairs books.

### 5.15 Education Mode
Every major tool has a collapsible "Learn" section: what it means, why it's
used, formula, simple example, interpretation, common mistakes, when it
becomes unreliable.

## 6. UI Requirements
Institutional research-desk aesthetic, information-dense but readable,
tables/charts over decoration, minimal animation.

Navigation: Dashboard, Scanner, Pairs, Stat Arb Lab, Options, Volatility,
Strategy Builder, Backtests, Signals, Paper Portfolio, News, Learn, Settings.

## 7. Testing Requirements
Unit tests required for all critical quantitative code: z-scores, hedge
ratios, returns, volatility, Greeks, P&L, backtest accounting, entry/exit
logic. Deterministic fixtures (no live network calls in unit tests).

## 8. Documentation Requirements
Keep `PROJECT_SPEC.md`, `ARCHITECTURE.md`, `ROADMAP.md`, `CLAUDE.md` current
as decisions change. Create `docs/strategies/`, `docs/statistics/`,
`docs/data/` as content warrants.

## 9. Development Process Constraints
- Small, phased delivery (see ROADMAP.md). Do not build ahead of the current
  phase without explicit instruction.
- Conserve context/tokens: inspect only relevant files, avoid rereading the
  whole repo, make surgical diffs, run tests instead of re-reading code,
  keep summaries short (files changed / what was implemented / tests run /
  open issues).
