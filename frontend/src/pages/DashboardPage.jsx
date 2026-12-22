import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowUpRight, RefreshCw } from "lucide-react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import {
  formatCurrency,
  formatDateTime,
  formatPrice,
  formatQuantity,
  formatSignedCurrency,
  toNumber,
} from "../utils/format";

const SLICE_COLORS = ["#3b82f6", "#22c55e", "#a855f7", "#f59e0b", "#ec4899"];

function pnlClass(value) {
  const num = toNumber(value);
  if (num > 0) return "text-green";
  if (num < 0) return "text-red";
  return "";
}

export default function DashboardPage() {
  const { token, user } = useAuth();
  const [summary, setSummary] = useState(null);
  const [recentTrades, setRecentTrades] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadDashboard = useCallback(async () => {
    if (!token) return;
    setError("");
    setLoading(true);
    try {
      const [summaryData, tradesData] = await Promise.all([
        api.getPortfolioSummary(token),
        api.getTrades(token, 0, 5),
      ]);
      setSummary(summaryData);
      setRecentTrades(tradesData.items || []);
    } catch (err) {
      setError(err.message || "Failed to load portfolio summary");
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const netValue = toNumber(summary?.net_liquidation_value);
  const cashValue = toNumber(summary?.cash_balance);
  const cashPct = netValue > 0 ? ((cashValue / netValue) * 100).toFixed(1) : "0.0";

  const allocationSlices = summary
    ? [
        ...summary.positions.map((pos, idx) => ({
          label: pos.ticker,
          value: toNumber(pos.market_value),
          color: SLICE_COLORS[idx % SLICE_COLORS.length],
        })),
        {
          label: "Cash",
          value: cashValue,
          color: "#475569",
        },
      ].filter((slice) => slice.value > 0)
    : [];

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Portfolio Dashboard</h1>
          <p className="page-subtitle">
            Signed in as <strong>{user?.username}</strong> — live valuation & P&amp;L
          </p>
        </div>

        <div style={{ display: "flex", gap: 10 }}>
          <button
            type="button"
            className="btn"
            onClick={loadDashboard}
            disabled={loading}
          >
            <RefreshCw size={15} />
            {loading ? "Refreshing..." : "Refresh"}
          </button>
          <Link to="/trade/AAPL" className="btn btn-primary">
            Trade Stocks
            <ArrowUpRight size={15} />
          </Link>
        </div>
      </div>

      {error && (
        <div className="error-banner" style={{ marginBottom: 16 }}>
          {error}
        </div>
      )}

      {loading && !summary ? (
        <div className="card text-muted">Loading portfolio metrics...</div>
      ) : (
        summary && (
          <>
            <div className="kpi-grid">
              <div className="card">
                <div className="kpi-label">Net Liquidation Value</div>
                <div className="kpi-value num">
                  {formatCurrency(summary.net_liquidation_value)}
                </div>
                <div className="kpi-sub">Cash + open positions</div>
              </div>

              <div className="card">
                <div className="kpi-label">Buying Power (Cash)</div>
                <div className="kpi-value num">
                  {formatCurrency(summary.cash_balance)}
                </div>
                <div className="kpi-sub num">{cashPct}% of portfolio</div>
              </div>

              <div className="card">
                <div className="kpi-label">Unrealized P&amp;L</div>
                <div className={`kpi-value num ${pnlClass(summary.total_unrealized_pnl)}`}>
                  {formatSignedCurrency(summary.total_unrealized_pnl)}
                </div>
                <div className="kpi-sub num">
                  Invested: {formatCurrency(summary.total_market_value)}
                </div>
              </div>

              <div className="card">
                <div className="kpi-label">Realized P&amp;L</div>
                <div className={`kpi-value num ${pnlClass(summary.total_realized_pnl)}`}>
                  {formatSignedCurrency(summary.total_realized_pnl)}
                </div>
                <div className="kpi-sub">Closed trades profit/loss</div>
              </div>
            </div>

            {netValue > 0 && (
              <div className="card" style={{ marginBottom: 16 }}>
                <div className="section-head" style={{ marginBottom: 4 }}>
                  <h2 className="section-title">Portfolio Allocation</h2>
                  <span className="text-muted num" style={{ fontSize: "0.82rem" }}>
                    {summary.positions.length} open position
                    {summary.positions.length === 1 ? "" : "s"}
                  </span>
                </div>

                <div className="allocation-bar">
                  {allocationSlices.map((slice) => (
                    <div
                      key={slice.label}
                      style={{
                        width: `${(slice.value / netValue) * 100}%`,
                        background: slice.color,
                      }}
                      title={`${slice.label}: ${formatCurrency(slice.value)}`}
                    />
                  ))}
                </div>

                <div className="allocation-legend">
                  {allocationSlices.map((slice) => (
                    <span key={slice.label} className="legend-item num">
                      <span
                        className="legend-dot"
                        style={{ background: slice.color }}
                      />
                      <span>{slice.label}</span>
                      <span className="text-muted">
                        {((slice.value / netValue) * 100).toFixed(1)}%
                      </span>
                    </span>
                  ))}
                </div>
              </div>
            )}

            <div className="dashboard-grid">
              <div className="card">
                <div className="section-head">
                  <h2 className="section-title">Open Holdings</h2>
                  <Link
                    to="/trade/AAPL"
                    className="ticker-link"
                    style={{ fontSize: "0.85rem" }}
                  >
                    + Place order
                  </Link>
                </div>

                {summary.positions.length === 0 ? (
                  <p className="text-muted" style={{ fontSize: "0.9rem" }}>
                    You have no open holdings yet. Use the search bar above or{" "}
                    <Link to="/trade/AAPL" className="ticker-link">
                      open the trade workspace
                    </Link>{" "}
                    to buy your first stock.
                  </p>
                ) : (
                  <div className="table-wrap">
                    <table className="data-table">
                      <thead>
                        <tr>
                          <th>Ticker</th>
                          <th className="align-right">Shares</th>
                          <th className="align-right">Avg Cost</th>
                          <th className="align-right">Price</th>
                          <th className="align-right">Market Value</th>
                          <th className="align-right">Unrealized P&amp;L</th>
                        </tr>
                      </thead>
                      <tbody>
                        {summary.positions.map((pos) => (
                          <tr key={pos.ticker}>
                            <td>
                              <Link to={`/trade/${pos.ticker}`} className="ticker-link">
                                {pos.ticker}
                              </Link>
                            </td>
                            <td className="align-right num">
                              {formatQuantity(pos.quantity)}
                            </td>
                            <td className="align-right num">
                              {formatPrice(pos.average_cost)}
                            </td>
                            <td className="align-right num">
                              {formatPrice(pos.current_price)}
                            </td>
                            <td className="align-right num">
                              {formatCurrency(pos.market_value)}
                            </td>
                            <td className={`align-right num ${pnlClass(pos.unrealized_pnl)}`}>
                              {formatSignedCurrency(pos.unrealized_pnl)}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>

              <div className="card">
                <div className="section-head">
                  <h2 className="section-title">Recent Activity</h2>
                  <Link
                    to="/history"
                    className="ticker-link"
                    style={{ fontSize: "0.85rem" }}
                  >
                    View all →
                  </Link>
                </div>

                {recentTrades.length === 0 ? (
                  <p className="text-muted" style={{ fontSize: "0.9rem" }}>
                    No executed trades yet.
                  </p>
                ) : (
                  <div className="activity-list">
                    {recentTrades.map((trade) => (
                      <div key={trade.id} className="activity-row">
                        <div>
                          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                            <span
                              className={`badge ${
                                trade.side === "BUY" ? "badge-buy" : "badge-sell"
                              }`}
                            >
                              {trade.side}
                            </span>
                            <Link to={`/trade/${trade.ticker}`} className="ticker-link">
                              {trade.ticker}
                            </Link>
                          </div>
                          <div className="text-muted" style={{ fontSize: "0.78rem", marginTop: 4 }}>
                            {formatDateTime(trade.created_at)}
                          </div>
                        </div>

                        <div style={{ textAlign: "right" }}>
                          <div className="num" style={{ fontWeight: 600 }}>
                            {formatCurrency(trade.total)}
                          </div>
                          <div className="text-muted num" style={{ fontSize: "0.78rem" }}>
                            {formatQuantity(trade.quantity)} @ {formatPrice(trade.price)}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </>
        )
      )}
    </div>
  );
}