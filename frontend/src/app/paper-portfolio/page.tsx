"use client";

import { useEffect, useState } from "react";

import { LineChart } from "@/components/charts/LineChart";
import { StatResultCard } from "@/components/pairs/StatResultCard";
import { TickerSearch } from "@/components/search/TickerSearch";
import {
  cancelOrder,
  createOrder,
  getPortfolio,
  getRiskDashboard,
  listOrders,
  processPendingOrders,
} from "@/lib/api";
import type {
  OrderRead,
  OrderSide,
  OrderType,
  PortfolioSummaryResponse,
  RiskDashboardResponse,
} from "@/types/api";

function money(v: number) {
  const sign = v < 0 ? "-" : "";
  return `${sign}$${Math.abs(v).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

export default function PaperPortfolioPage() {
  const [symbol, setSymbol] = useState("AAPL");
  const [side, setSide] = useState<OrderSide>("buy");
  const [quantity, setQuantity] = useState(10);
  const [orderType, setOrderType] = useState<OrderType>("market");
  const [limitPrice, setLimitPrice] = useState<number>(0);

  const [portfolio, setPortfolio] = useState<PortfolioSummaryResponse | null>(null);
  const [orders, setOrders] = useState<OrderRead[]>([]);
  const [risk, setRisk] = useState<RiskDashboardResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [placing, setPlacing] = useState(false);

  function loadAll() {
    getPortfolio().then(setPortfolio).catch((e: Error) => setError(e.message));
    listOrders().then(setOrders).catch(() => {});
    getRiskDashboard().then(setRisk).catch(() => {});
  }

  useEffect(() => {
    loadAll();
  }, []);

  function submitOrder() {
    setPlacing(true);
    setError(null);
    createOrder({
      symbol,
      side,
      quantity,
      order_type: orderType,
      limit_price: orderType === "limit" ? limitPrice : undefined,
    })
      .then(() => loadAll())
      .catch((e: Error) => setError(e.message))
      .finally(() => setPlacing(false));
  }

  function doCancel(orderId: number) {
    cancelOrder(orderId).then(loadAll).catch((e: Error) => setError(e.message));
  }

  function doProcessPending() {
    processPendingOrders().then(loadAll).catch((e: Error) => setError(e.message));
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <h1 style={{ fontSize: 18, fontWeight: 600, margin: 0 }}>Paper Portfolio</h1>

      <div className="panel" style={{ display: "flex", gap: 16, flexWrap: "wrap", alignItems: "flex-end" }}>
        <div>
          <div className="text-dim" style={{ fontSize: 11, marginBottom: 2 }}>
            Symbol
          </div>
          <TickerSearch onSelect={setSymbol} />
        </div>
        <div>
          <div className="text-dim" style={{ fontSize: 11, marginBottom: 2 }}>
            Side
          </div>
          <select value={side} onChange={(e) => setSide(e.target.value as OrderSide)}>
            <option value="buy">buy</option>
            <option value="sell">sell</option>
          </select>
        </div>
        <div>
          <div className="text-dim" style={{ fontSize: 11, marginBottom: 2 }}>
            Quantity
          </div>
          <input type="number" min={1} value={quantity} onChange={(e) => setQuantity(Number(e.target.value))} style={{ width: 80 }} />
        </div>
        <div>
          <div className="text-dim" style={{ fontSize: 11, marginBottom: 2 }}>
            Order type
          </div>
          <select value={orderType} onChange={(e) => setOrderType(e.target.value as OrderType)}>
            <option value="market">market</option>
            <option value="limit">limit</option>
          </select>
        </div>
        {orderType === "limit" && (
          <div>
            <div className="text-dim" style={{ fontSize: 11, marginBottom: 2 }}>
              Limit price
            </div>
            <input
              type="number"
              value={limitPrice}
              onChange={(e) => setLimitPrice(Number(e.target.value))}
              style={{ width: 90 }}
            />
          </div>
        )}
        <button onClick={submitOrder} disabled={placing}>
          {placing ? "Placing..." : "Place order"}
        </button>
        <button onClick={doProcessPending} className="text-dim">
          Process pending
        </button>
        <span className="text-dim mono" style={{ fontSize: 11 }}>
          {symbol} · mock provider, no real money
        </span>
      </div>

      {error && <div className="panel text-red">{error}</div>}

      {portfolio && (
        <div className="panel">
          <div className="text-dim" style={{ fontSize: 12, marginBottom: 8 }}>
            {portfolio.account_name} account
          </div>
          <div className="mono" style={{ display: "grid", gridTemplateColumns: "repeat(6, 1fr)", gap: 12 }}>
            <Stat label="Cash" value={money(portfolio.cash)} />
            <Stat label="Total Equity" value={money(portfolio.total_equity)} />
            <Stat
              label="Total Return"
              value={`${(portfolio.total_return_pct * 100).toFixed(2)}%`}
              cls={portfolio.total_return_pct >= 0 ? "text-green" : "text-red"}
            />
            <Stat label="Unrealized P&L" value={money(portfolio.total_unrealized_pnl)} cls={portfolio.total_unrealized_pnl >= 0 ? "text-green" : "text-red"} />
            <Stat label="Realized P&L" value={money(portfolio.total_realized_pnl)} cls={portfolio.total_realized_pnl >= 0 ? "text-green" : "text-red"} />
            <Stat label="Gross / Net Exposure" value={`${money(portfolio.gross_exposure)} / ${money(portfolio.net_exposure)}`} />
          </div>
        </div>
      )}

      <div className="panel" style={{ padding: 0, overflowX: "auto" }}>
        <div className="text-dim" style={{ fontSize: 12, padding: "10px 10px 0" }}>
          Positions
        </div>
        <table className="mono" style={{ width: "100%", borderCollapse: "collapse", fontSize: 12, marginTop: 8 }}>
          <thead>
            <tr style={{ textAlign: "left", borderBottom: "1px solid var(--border)" }}>
              {["Symbol", "Qty", "Avg Cost", "Price", "Market Value", "Unrealized", "Realized"].map((h) => (
                <th key={h} style={{ padding: "6px 10px", fontWeight: 600 }}>
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {portfolio?.positions.map((p) => (
              <tr key={p.symbol} style={{ borderBottom: "1px solid var(--border)" }}>
                <td style={{ padding: "6px 10px" }}>{p.symbol}</td>
                <td style={{ padding: "6px 10px" }} className={p.quantity >= 0 ? "text-green" : "text-red"}>
                  {p.quantity}
                </td>
                <td style={{ padding: "6px 10px" }}>{p.avg_cost.toFixed(2)}</td>
                <td style={{ padding: "6px 10px" }}>{p.current_price.toFixed(2)}</td>
                <td style={{ padding: "6px 10px" }}>{money(p.market_value)}</td>
                <td style={{ padding: "6px 10px" }} className={p.unrealized_pnl >= 0 ? "text-green" : "text-red"}>
                  {money(p.unrealized_pnl)}
                </td>
                <td style={{ padding: "6px 10px" }} className="text-dim">
                  {money(p.realized_pnl)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {portfolio && portfolio.positions.length === 0 && (
          <div className="text-dim" style={{ padding: 12, fontSize: 12 }}>
            No open positions.
          </div>
        )}
      </div>

      <div className="panel" style={{ padding: 0, overflowX: "auto" }}>
        <div className="text-dim" style={{ fontSize: 12, padding: "10px 10px 0" }}>
          Orders
        </div>
        <table className="mono" style={{ width: "100%", borderCollapse: "collapse", fontSize: 12, marginTop: 8 }}>
          <thead>
            <tr style={{ textAlign: "left", borderBottom: "1px solid var(--border)" }}>
              {["Symbol", "Side", "Type", "Qty", "Limit", "Fill", "Status", "Placed", ""].map((h) => (
                <th key={h} style={{ padding: "6px 10px", fontWeight: 600 }}>
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {orders.map((o) => (
              <tr key={o.id} style={{ borderBottom: "1px solid var(--border)" }}>
                <td style={{ padding: "6px 10px" }}>{o.symbol}</td>
                <td style={{ padding: "6px 10px" }} className={o.side === "buy" ? "text-green" : "text-red"}>
                  {o.side}
                </td>
                <td style={{ padding: "6px 10px" }} className="text-dim">
                  {o.order_type}
                </td>
                <td style={{ padding: "6px 10px" }}>{o.quantity}</td>
                <td style={{ padding: "6px 10px" }}>{o.limit_price?.toFixed(2) ?? "—"}</td>
                <td style={{ padding: "6px 10px" }}>{o.fill_price?.toFixed(2) ?? "—"}</td>
                <td style={{ padding: "6px 10px" }}>{o.status}</td>
                <td style={{ padding: "6px 10px" }} className="text-dim">
                  {new Date(o.created_at).toLocaleString()}
                </td>
                <td style={{ padding: "6px 10px" }}>
                  {o.status === "pending" && (
                    <button onClick={() => doCancel(o.id)} style={{ fontSize: 11, padding: "2px 6px" }}>
                      Cancel
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {orders.length === 0 && (
          <div className="text-dim" style={{ padding: 12, fontSize: 12 }}>
            No orders yet.
          </div>
        )}
      </div>

      {risk && (
        <>
          <div className="panel">
            <div className="text-dim" style={{ fontSize: 12, marginBottom: 8 }}>
              Risk dashboard — benchmark {risk.benchmark_symbol}, as of {risk.as_of}
            </div>
            <div className="mono" style={{ display: "grid", gridTemplateColumns: "repeat(6, 1fr)", gap: 12 }}>
              <Stat label="Gross Exposure" value={money(risk.gross_exposure)} />
              <Stat label="Net Exposure" value={money(risk.net_exposure)} />
              <Stat label="Max Weight" value={`${(risk.concentration.max_weight * 100).toFixed(0)}%`} />
              <Stat label="Portfolio Beta" value={risk.portfolio_beta !== null ? risk.portfolio_beta.toFixed(2) : "n/a"} />
              <Stat label="Ann. Volatility" value={risk.portfolio_volatility !== null ? `${(risk.portfolio_volatility * 100).toFixed(1)}%` : "n/a"} />
              <Stat label="Max Drawdown" value={risk.max_drawdown !== null ? `${(risk.max_drawdown * 100).toFixed(1)}%` : "n/a"} />
            </div>
            {risk.warnings.length > 0 && (
              <div className="text-red" style={{ fontSize: 11, marginTop: 8 }}>
                {risk.warnings.map((w) => (
                  <div key={w}>Warning: {w}</div>
                ))}
              </div>
            )}
          </div>

          {risk.var_95 && <StatResultCard title="Parametric VaR (95%, 1-day)" stat={risk.var_95} />}

          {risk.neutrality && (
            <div className="panel">
              <div className="text-dim" style={{ fontSize: 12, marginBottom: 8 }}>
                Neutrality checks
              </div>
              <div className="mono" style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 12 }}>
                <NeutralityStat label="Dollar-neutral" ok={risk.neutrality.dollar_neutral} />
                <NeutralityStat label="Beta-neutral" ok={risk.neutrality.beta_neutral} />
                <NeutralityStat label="Sector-neutral" ok={risk.neutrality.sector_neutral} />
              </div>
            </div>
          )}

          {risk.equity_curve.length > 1 && (
            <div className="panel">
              <div className="text-dim" style={{ fontSize: 12, marginBottom: 8 }}>
                Reconstructed equity curve
              </div>
              <LineChart
                series={[{ name: "equity", color: "#3fbf7f", data: risk.equity_curve.map((p) => ({ ts: p.ts, value: p.equity })) }]}
              />
            </div>
          )}

          <div className="panel text-dim" style={{ fontSize: 11 }}>
            Greeks exposure is not shown — the paper broker only trades equities, no options positions to
            compute Greeks from.
          </div>
        </>
      )}
    </div>
  );
}

function Stat({ label, value, cls }: { label: string; value: string; cls?: string }) {
  return (
    <div>
      <div className="text-dim" style={{ fontSize: 11 }}>
        {label}
      </div>
      <div className={cls} style={{ fontSize: 14, fontWeight: 600 }}>
        {value}
      </div>
    </div>
  );
}

function NeutralityStat({ label, ok }: { label: string; ok: boolean }) {
  return (
    <div>
      <div className="text-dim" style={{ fontSize: 11 }}>
        {label}
      </div>
      <div className={ok ? "text-green" : "text-red"} style={{ fontSize: 14, fontWeight: 600 }}>
        {ok ? "Yes" : "No"}
      </div>
    </div>
  );
}
