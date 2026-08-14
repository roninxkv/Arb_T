import type {
  BacktestRead,
  BacktestRunRequest,
  BacktestSummary,
  BasketHedgeRunRequest,
  BasketHedgeResponse,
  DispersionResponse,
  ExplainKind,
  ExplainResponse,
  KalmanRunRequest,
  KalmanResponse,
  NewsArticleRead,
  OptionChainResponse,
  OrderRead,
  OrderRequest,
  PairAnalysis,
  PCARunRequest,
  PCAResponse,
  PortfolioSummaryResponse,
  PriceBar,
  RiskDashboardResponse,
  ScanResponse,
  Signal,
  SkewResponse,
  StrategyAnalysisResponse,
  StrategyBuildRequest,
  StrategyCatalogEntry,
  SymbolInfo,
  TermStructureResponse,
  UniverseInfo,
  VolatilitySummaryResponse,
  VolRelativeValueResponse,
  Watchlist,
} from "@/types/api";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000/api";

async function request<T>(
  path: string,
  opts?: { method?: string; body?: unknown }
): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    cache: "no-store",
    method: opts?.method ?? "GET",
    headers: opts?.body ? { "Content-Type": "application/json" } : undefined,
    body: opts?.body ? JSON.stringify(opts.body) : undefined,
  });
  if (!res.ok) {
    const detail = await res.text();
    throw new Error(`API error ${res.status}: ${detail}`);
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export function searchTickers(query: string): Promise<SymbolInfo[]> {
  return request<SymbolInfo[]>(`/tickers/search?q=${encodeURIComponent(query)}`);
}

export function getPrices(
  symbol: string,
  opts?: { start?: string; end?: string; timeframe?: string }
): Promise<PriceBar[]> {
  const params = new URLSearchParams();
  if (opts?.start) params.set("start", opts.start);
  if (opts?.end) params.set("end", opts.end);
  if (opts?.timeframe) params.set("timeframe", opts.timeframe);
  const qs = params.toString();
  return request<PriceBar[]>(`/prices/${encodeURIComponent(symbol)}${qs ? `?${qs}` : ""}`);
}

export function analyzePair(
  symbolA: string,
  symbolB: string,
  opts?: { start?: string; end?: string; window?: number }
): Promise<PairAnalysis> {
  const params = new URLSearchParams({ symbol_a: symbolA, symbol_b: symbolB });
  if (opts?.start) params.set("start", opts.start);
  if (opts?.end) params.set("end", opts.end);
  if (opts?.window) params.set("window", String(opts.window));
  return request<PairAnalysis>(`/pairs/analyze?${params.toString()}`);
}

export function getUniverse(): Promise<UniverseInfo> {
  return request<UniverseInfo>("/universe");
}

export function listWatchlists(): Promise<Watchlist[]> {
  return request<Watchlist[]>("/watchlists");
}

export function createWatchlist(name: string, symbols: string[]): Promise<Watchlist> {
  return request<Watchlist>("/watchlists", { method: "POST", body: { name, symbols } });
}

export function deleteWatchlist(id: number): Promise<void> {
  return request<void>(`/watchlists/${id}`, { method: "DELETE" });
}

export function scanPairs(opts: {
  symbols?: string;
  watchlistId?: number;
  start?: string;
  end?: string;
  window?: number;
}): Promise<ScanResponse> {
  const params = new URLSearchParams();
  if (opts.symbols) params.set("symbols", opts.symbols);
  if (opts.watchlistId) params.set("watchlist_id", String(opts.watchlistId));
  if (opts.start) params.set("start", opts.start);
  if (opts.end) params.set("end", opts.end);
  if (opts.window) params.set("window", String(opts.window));
  const qs = params.toString();
  return request<ScanResponse>(`/scanner${qs ? `?${qs}` : ""}`);
}

export function listSignals(status?: string): Promise<Signal[]> {
  const qs = status ? `?status=${encodeURIComponent(status)}` : "";
  return request<Signal[]>(`/signals${qs}`);
}

export function refreshSignals(opts: {
  pairs?: [string, string][];
  watchlist?: string;
  start?: string;
  end?: string;
  window?: number;
  candidate_z?: number;
  entry_z?: number;
  exit_z?: number;
}): Promise<Signal[]> {
  return request<Signal[]>("/signals/refresh", { method: "POST", body: opts });
}

export function listBacktests(): Promise<BacktestSummary[]> {
  return request<BacktestSummary[]>("/backtests");
}

export function createBacktest(body: BacktestRunRequest): Promise<BacktestRead> {
  return request<BacktestRead>("/backtests", { method: "POST", body });
}

export function getBacktest(id: number): Promise<BacktestRead> {
  return request<BacktestRead>(`/backtests/${id}`);
}

export function getOptionChain(
  symbol: string,
  opts?: { asOf?: string; expiration?: string }
): Promise<OptionChainResponse> {
  const params = new URLSearchParams({ symbol });
  if (opts?.asOf) params.set("as_of", opts.asOf);
  if (opts?.expiration) params.set("expiration", opts.expiration);
  return request<OptionChainResponse>(`/options/chain?${params.toString()}`);
}

export function getVolatilitySummary(symbol: string, asOf?: string): Promise<VolatilitySummaryResponse> {
  const params = new URLSearchParams({ symbol });
  if (asOf) params.set("as_of", asOf);
  return request<VolatilitySummaryResponse>(`/volatility/summary?${params.toString()}`);
}

export function getTermStructure(symbol: string, asOf?: string): Promise<TermStructureResponse> {
  const params = new URLSearchParams({ symbol });
  if (asOf) params.set("as_of", asOf);
  return request<TermStructureResponse>(`/volatility/term-structure?${params.toString()}`);
}

export function getSkew(symbol: string, expiration: string, asOf?: string): Promise<SkewResponse> {
  const params = new URLSearchParams({ symbol, expiration });
  if (asOf) params.set("as_of", asOf);
  return request<SkewResponse>(`/volatility/skew?${params.toString()}`);
}

export function getDispersion(opts?: {
  index?: string;
  components?: string;
  weights?: string;
  asOf?: string;
}): Promise<DispersionResponse> {
  const params = new URLSearchParams();
  if (opts?.index) params.set("index", opts.index);
  if (opts?.components) params.set("components", opts.components);
  if (opts?.weights) params.set("weights", opts.weights);
  if (opts?.asOf) params.set("as_of", opts.asOf);
  const qs = params.toString();
  return request<DispersionResponse>(`/volatility/dispersion${qs ? `?${qs}` : ""}`);
}

export function getStrategyCatalog(): Promise<StrategyCatalogEntry[]> {
  return request<StrategyCatalogEntry[]>("/strategies/catalog");
}

export function buildStrategy(body: StrategyBuildRequest): Promise<StrategyAnalysisResponse> {
  return request<StrategyAnalysisResponse>("/strategies/build", { method: "POST", body });
}

export function getNews(opts?: {
  symbols?: string;
  watchlistId?: number;
  symbolA?: string;
  symbolB?: string;
  since?: string;
  limit?: number;
}): Promise<NewsArticleRead[]> {
  const params = new URLSearchParams();
  if (opts?.symbols) params.set("symbols", opts.symbols);
  if (opts?.watchlistId) params.set("watchlist_id", String(opts.watchlistId));
  if (opts?.symbolA) params.set("symbol_a", opts.symbolA);
  if (opts?.symbolB) params.set("symbol_b", opts.symbolB);
  if (opts?.since) params.set("since", opts.since);
  if (opts?.limit) params.set("limit", String(opts.limit));
  const qs = params.toString();
  return request<NewsArticleRead[]>(`/news${qs ? `?${qs}` : ""}`);
}

export function explain(kind: ExplainKind, data: Record<string, unknown>): Promise<ExplainResponse> {
  return request<ExplainResponse>("/explain", { method: "POST", body: { kind, data } });
}

export function getPortfolio(account = "default"): Promise<PortfolioSummaryResponse> {
  return request<PortfolioSummaryResponse>(`/paper/portfolio?account=${encodeURIComponent(account)}`);
}

export function listOrders(account = "default"): Promise<OrderRead[]> {
  return request<OrderRead[]>(`/paper/orders?account=${encodeURIComponent(account)}`);
}

export function createOrder(body: OrderRequest, account = "default"): Promise<OrderRead> {
  return request<OrderRead>(`/paper/orders?account=${encodeURIComponent(account)}`, { method: "POST", body });
}

export function cancelOrder(orderId: number, account = "default"): Promise<OrderRead> {
  return request<OrderRead>(`/paper/orders/${orderId}/cancel?account=${encodeURIComponent(account)}`, {
    method: "POST",
  });
}

export function processPendingOrders(account = "default"): Promise<OrderRead[]> {
  return request<OrderRead[]>(`/paper/orders/process-pending?account=${encodeURIComponent(account)}`, {
    method: "POST",
  });
}

export function getRiskDashboard(opts?: {
  account?: string;
  benchmark?: string;
  lookbackDays?: number;
}): Promise<RiskDashboardResponse> {
  const params = new URLSearchParams();
  if (opts?.account) params.set("account", opts.account);
  if (opts?.benchmark) params.set("benchmark", opts.benchmark);
  if (opts?.lookbackDays) params.set("lookback_days", String(opts.lookbackDays));
  const qs = params.toString();
  return request<RiskDashboardResponse>(`/risk/dashboard${qs ? `?${qs}` : ""}`);
}

export function runPCA(body: PCARunRequest): Promise<PCAResponse> {
  return request<PCAResponse>("/stat-arb/pca", { method: "POST", body });
}

export function runKalmanHedge(body: KalmanRunRequest): Promise<KalmanResponse> {
  return request<KalmanResponse>("/stat-arb/kalman-hedge", { method: "POST", body });
}

export function runBasketHedge(body: BasketHedgeRunRequest): Promise<BasketHedgeResponse> {
  return request<BasketHedgeResponse>("/stat-arb/basket-hedge", { method: "POST", body });
}

export function getVolRelativeValue(opts?: { symbols?: string; asOf?: string }): Promise<VolRelativeValueResponse> {
  const params = new URLSearchParams();
  if (opts?.symbols) params.set("symbols", opts.symbols);
  if (opts?.asOf) params.set("as_of", opts.asOf);
  const qs = params.toString();
  return request<VolRelativeValueResponse>(`/stat-arb/vol-relative-value${qs ? `?${qs}` : ""}`);
}
