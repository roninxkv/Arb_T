export interface SymbolInfo {
  symbol: string;
  name: string;
  asset_class: string;
  exchange: string | null;
}

export interface PriceBar {
  ts: string;
  timeframe: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number | null;
  source: string;
}

export interface PricePoint {
  ts: string;
  close: number;
}

export interface SeriesPoint {
  ts: string;
  value: number;
}

export interface StatResult {
  result: number | boolean | null;
  interpretation: string;
  statistics: Record<string, number>;
  significance: Record<string, unknown>;
  warnings: string[];
  assumptions: string[];
}

export interface PairAnalysis {
  symbol_a: string;
  symbol_b: string;
  start: string;
  end: string;
  window: number;
  prices_a: PricePoint[];
  prices_b: PricePoint[];
  correlation: number;
  rolling_correlation: SeriesPoint[];
  hedge_ratio: number;
  rolling_hedge_ratio: SeriesPoint[];
  spread: SeriesPoint[];
  zscore: SeriesPoint[];
  cointegration: StatResult;
  adf_on_spread: StatResult;
  half_life: StatResult;
  warnings: string[];
}

export interface UniverseInfo {
  default_symbols: string[];
  sectors: Record<string, string[]>;
}

export interface Watchlist {
  id: number;
  name: string;
  symbols: string[];
  created_at: string;
}

export interface PairScanResult {
  symbol_a: string;
  symbol_b: string;
  n_bars: number;
  correlation: number;
  rolling_correlation_stability: number;
  hedge_ratio: number;
  is_cointegrated: boolean;
  cointegration_p_value: number;
  is_stationary_spread: boolean;
  adf_p_value: number;
  current_zscore: number;
  max_abs_zscore: number;
  half_life: number | null;
}

export interface ScanResponse {
  universe: string[];
  window: number;
  results: PairScanResult[];
  skipped: string[];
}

export type SignalStatus = "watching" | "candidate" | "triggered" | "open" | "closed" | "invalidated";

export interface Signal {
  id: number;
  strategy: string;
  symbol_a: string;
  symbol_b: string;
  status: SignalStatus;
  signal_type: string | null;
  signal_strength: number | null;
  confidence: number | null;
  entry_condition: string | null;
  exit_condition: string | null;
  current_values: Record<string, number>;
  historical_context: Record<string, unknown>;
  risk_factors: string[];
  evidence: {
    cointegration: StatResult;
    adf_on_spread: StatResult;
    half_life: StatResult | null;
  };
  created_at: string;
  updated_at: string;
}

export interface BacktestRunRequest {
  symbol_a: string;
  symbol_b: string;
  start?: string;
  end?: string;
  name?: string;
  window?: number;
  entry_z?: number;
  exit_z?: number;
  stop_z?: number;
  max_holding_period?: number | null;
  initial_capital?: number;
  position_size_pct?: number;
  transaction_cost_bps?: number;
  slippage_bps?: number;
}

export interface Trade {
  entry_ts: string;
  exit_ts: string;
  direction: string;
  entry_zscore: number;
  exit_zscore: number;
  hedge_ratio: number;
  shares_a: number;
  shares_b: number;
  entry_price_a: number;
  entry_price_b: number;
  exit_price_a: number;
  exit_price_b: number;
  pnl: number;
  return_pct: number;
  holding_period: number;
  exit_reason: string;
}

export interface EquityPointRead {
  ts: string;
  equity: number;
  drawdown: number;
}

export interface BacktestSummary {
  id: number;
  name: string | null;
  symbol_a: string;
  symbol_b: string;
  start: string;
  end: string;
  metrics: Record<string, number>;
  created_at: string;
}

export interface BacktestRead extends BacktestSummary {
  params: Record<string, unknown>;
  equity_curve: EquityPointRead[];
  trades: Trade[];
  warnings: string[];
}

export type OptionType = "call" | "put";

export interface OptionContractRead {
  symbol: string;
  expiration: string;
  strike: number;
  option_type: OptionType;
  bid: number;
  ask: number;
  mid: number;
  last: number | null;
  volume: number | null;
  open_interest: number | null;
  implied_volatility: number | null;
  delta: number | null;
  gamma: number | null;
  theta: number | null;
  vega: number | null;
  rho: number | null;
  moneyness: number;
  intrinsic_value: number;
  extrinsic_value: number | null;
  breakeven: number;
  days_to_expiry: number;
}

export interface OptionChainResponse {
  symbol: string;
  as_of: string;
  spot: number;
  risk_free_rate: number;
  expirations: string[];
  contracts: OptionContractRead[];
  warnings: string[];
}

export interface SurfacePoint {
  x: number;
  y: number;
}

export interface TermStructureResponse {
  symbol: string;
  as_of: string;
  points: SurfacePoint[];
  fit: StatResult;
}

export interface SkewResponse {
  symbol: string;
  expiration: string;
  as_of: string;
  points: SurfacePoint[];
  fit: StatResult;
}

export interface VolatilitySummaryResponse {
  symbol: string;
  as_of: string;
  current_iv: number;
  current_rv: number;
  iv_vs_rv: { iv: number; rv: number; spread: number; ratio: number };
  iv_percentile: number;
  iv_rank: number | null;
  regime: StatResult | null;
  warnings: string[];
}

export interface DispersionResponse {
  index_symbol: string;
  component_symbols: string[];
  weights: Record<string, number>;
  fit: StatResult;
}

export type StrategyName =
  | "vertical_spread"
  | "straddle"
  | "strangle"
  | "butterfly"
  | "iron_condor"
  | "collar"
  | "covered_call"
  | "cash_secured_put"
  | "calendar_spread"
  | "diagonal_spread";

export interface StrategyCatalogEntry {
  name: StrategyName;
  strategy_type: string;
  required_strikes: string[];
  needs_option_type: boolean;
  needs_direction: boolean;
  needs_stock_entry_price: boolean;
  needs_two_expirations: boolean;
  description: string;
}

export interface StrategyBuildRequest {
  symbol: string;
  strategy: StrategyName;
  as_of?: string;
  expiration?: string;
  near_expiration?: string;
  far_expiration?: string;
  strikes: Record<string, number>;
  option_type?: OptionType;
  direction?: "long" | "short";
  stock_entry_price?: number;
  shares?: number;
}

export interface LegRead {
  kind: "option" | "stock";
  option_type: OptionType | null;
  strike: number | null;
  expiration: string | null;
  direction: "long" | "short";
  entry_price: number;
  quantity: number;
  entry_iv: number | null;
}

export interface PayoffPointRead {
  spot: number;
  pnl: number;
}

export interface PortfolioGreeksRead {
  delta: number;
  gamma: number;
  theta: number;
  vega: number;
  rho: number;
}

export interface StrategyAnalysisResponse {
  symbol: string;
  strategy: string;
  strategy_type: string | null;
  spot: number;
  trade_date: string;
  legs: LegRead[];
  net_cost: number;
  max_profit: number | null;
  max_loss: number | null;
  breakevens: number[];
  greeks: PortfolioGreeksRead;
  payoff_at_expiration: PayoffPointRead[];
  expiration_view: string;
  warnings: string[];
  assumptions: string[];
}

export interface NewsArticleRead {
  id: number;
  headline: string;
  source: string;
  published_at: string;
  tickers: string[];
  url: string;
  summary: string;
  sentiment: number | null;
  created_at: string;
}

export type ExplainKind =
  | "signal"
  | "stat_test"
  | "pair_breakdown"
  | "options_structure"
  | "news_summary"
  | "overlooked_risks";

export interface ExplainResponse {
  kind: string;
  text: string;
  source: string;
}

export type OrderSide = "buy" | "sell";
export type OrderType = "market" | "limit";
export type OrderStatus = "pending" | "filled" | "cancelled";

export interface OrderRequest {
  symbol: string;
  side: OrderSide;
  quantity: number;
  order_type?: OrderType;
  limit_price?: number | null;
}

export interface OrderRead {
  id: number;
  symbol: string;
  side: string;
  order_type: string;
  quantity: number;
  limit_price: number | null;
  status: string;
  fill_price: number | null;
  created_at: string;
  filled_at: string | null;
}

export interface PositionRead {
  symbol: string;
  quantity: number;
  avg_cost: number;
  current_price: number;
  market_value: number;
  unrealized_pnl: number;
  realized_pnl: number;
}

export interface PortfolioSummaryResponse {
  account_name: string;
  cash: number;
  initial_cash: number;
  positions: PositionRead[];
  gross_exposure: number;
  net_exposure: number;
  total_market_value: number;
  total_unrealized_pnl: number;
  total_realized_pnl: number;
  total_equity: number;
  total_return_pct: number;
}

export interface RiskEquityPoint {
  ts: string;
  equity: number;
  drawdown: number;
}

export interface RiskDashboardResponse {
  account_name: string;
  as_of: string;
  benchmark_symbol: string;
  gross_exposure: number;
  net_exposure: number;
  concentration: { max_weight: number; herfindahl: number; weights: Record<string, number> };
  portfolio_beta: number | null;
  portfolio_volatility: number | null;
  var_95: StatResult | null;
  equity_curve: RiskEquityPoint[];
  max_drawdown: number | null;
  neutrality: {
    dollar_neutral: boolean;
    beta_neutral: boolean;
    sector_neutral: boolean;
    max_sector_weight: number;
    thresholds: { dollar: number; beta: number; sector: number };
  } | null;
  warnings: string[];
}

export interface PCARunRequest {
  symbols: string[];
  start?: string;
  end?: string;
  n_components?: number;
}

export interface PCAFactorPoint {
  ts: string;
  values: Record<string, number>;
}

export interface PCAResponse {
  symbols: string[];
  n_components: number;
  explained_variance_ratio: number[];
  cumulative_variance_ratio: number[];
  loadings: Record<string, number[]>;
  factor_returns: PCAFactorPoint[];
  warnings: string[];
}

export interface KalmanRunRequest {
  symbol_a: string;
  symbol_b: string;
  start?: string;
  end?: string;
  delta?: number;
  observation_variance?: number;
}

export interface KalmanPoint {
  ts: string;
  alpha: number;
  beta: number;
  zscore: number;
}

export interface KalmanResponse {
  symbol_a: string;
  symbol_b: string;
  points: KalmanPoint[];
  current_beta: number;
  current_zscore: number;
  assumptions: string[];
}

export interface BasketHedgeRunRequest {
  target_symbol: string;
  basket_symbols: string[];
  start?: string;
  end?: string;
}

export interface BasketHedgeResponse {
  target_symbol: string;
  basket_symbols: string[];
  fit: StatResult;
  spread: SeriesPoint[];
  spread_stationarity: StatResult | null;
  warnings: string[];
}

export interface VolRelativeValueEntry {
  symbol: string;
  current_iv: number;
  current_rv: number;
  iv_minus_rv: number;
  iv_percentile: number;
}

export interface VolRelativeValueResponse {
  universe: string[];
  as_of: string;
  results: VolRelativeValueEntry[];
  skipped: string[];
}
