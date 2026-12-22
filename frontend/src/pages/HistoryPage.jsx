import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ChevronLeft, ChevronRight, RefreshCw } from "lucide-react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import {
  formatCurrency,
  formatDateTime,
  formatPrice,
  formatQuantity,
} from "../utils/format";

export default function HistoryPage() {
  const { token } = useAuth();
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [offset, setOffset] = useState(0);
  const [limit, setLimit] = useState(20);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadTrades = useCallback(async () => {
    if (!token) return;
    setLoading(true);
    setError("");
    try {
      const data = await api.getTrades(token, offset, limit);
      setItems(data.items || []);
      setTotal(data.total || 0);
    } catch (err) {
      setError(err.message || "Failed to load trade history");
    } finally {
      setLoading(false);
    }
  }, [token, offset, limit]);

  useEffect(() => {
    loadTrades();
  }, [loadTrades]);

  const startRow = total === 0 ? 0 : offset + 1;
  const endRow = Math.min(offset + items.length, total);
  const hasPrev = offset > 0;
  const hasNext = offset + limit < total;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Trade History</h1>
          <p className="page-subtitle">
            Immutable ledger of your executed paper orders
          </p>
        </div>

        <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
          <select
            className="input"
            style={{ width: "auto", padding: "8px 12px" }}
            value={limit}
            onChange={(e) => {
              setOffset(0);
              setLimit(Number(e.target.value));
            }}
            aria-label="Rows per page"
          >
            <option value={10}>10 / page</option>
            <option value={20}>20 / page</option>
            <option value={50}>50 / page</option>
          </select>

          <button
            type="button"
            className="btn"
            onClick={loadTrades}
            disabled={loading}
          >
            <RefreshCw size={15} />
            {loading ? "Refreshing..." : "Refresh"}
          </button>
        </div>
      </div>

      {error && (
        <div className="error-banner" style={{ marginBottom: 16 }}>
          {error}
        </div>
      )}

      <div className="card">
        {loading && items.length === 0 ? (
          <p className="text-muted">Loading trade history...</p>
        ) : items.length === 0 ? (
          <p className="text-muted" style={{ fontSize: "0.92rem" }}>
            No trades recorded yet.{" "}
            <Link to="/trade/AAPL" className="ticker-link">
              Place your first order
            </Link>
            .
          </p>
        ) : (
          <>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Ticker</th>
                    <th>Side</th>
                    <th className="align-right">Quantity</th>
                    <th className="align-right">Fill Price</th>
                    <th className="align-right">Total</th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((trade) => (
                    <tr key={trade.id}>
                      <td className="text-muted">
                        {formatDateTime(trade.created_at)}
                      </td>
                      <td>
                        <Link to={`/trade/${trade.ticker}`} className="ticker-link">
                          {trade.ticker}
                        </Link>
                      </td>
                      <td>
                        <span
                          className={`badge ${
                            trade.side === "BUY" ? "badge-buy" : "badge-sell"
                          }`}
                        >
                          {trade.side}
                        </span>
                      </td>
                      <td className="align-right num">
                        {formatQuantity(trade.quantity)}
                      </td>
                      <td className="align-right num">
                        {formatPrice(trade.price)}
                      </td>
                      <td className="align-right num" style={{ fontWeight: 600 }}>
                        {formatCurrency(trade.total)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                flexWrap: "wrap",
                gap: 12,
                marginTop: 14,
                paddingTop: 12,
                borderTop: "1px solid var(--border-subtle)",
              }}
            >
              <span className="text-muted num" style={{ fontSize: "0.84rem" }}>
                Showing {startRow}–{endRow} of {total} trade
                {total === 1 ? "" : "s"}
              </span>

              <div style={{ display: "flex", gap: 8 }}>
                <button
                  type="button"
                  className="btn"
                  disabled={!hasPrev || loading}
                  onClick={() => setOffset((prev) => Math.max(0, prev - limit))}
                >
                  <ChevronLeft size={15} />
                  Previous
                </button>
                <button
                  type="button"
                  className="btn"
                  disabled={!hasNext || loading}
                  onClick={() => setOffset((prev) => prev + limit)}
                >
                  Next
                  <ChevronRight size={15} />
                </button>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}