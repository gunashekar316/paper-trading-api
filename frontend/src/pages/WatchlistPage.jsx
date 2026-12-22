import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Plus, RefreshCw, Trash2 } from "lucide-react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { formatDateTime, formatPrice } from "../utils/format";

export default function WatchlistPage() {
  const { token } = useAuth();
  const [items, setItems] = useState([]);
  const [prices, setPrices] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [newTicker, setNewTicker] = useState("");
  const [adding, setAdding] = useState(false);
  const [formError, setFormError] = useState("");
  const [removingTicker, setRemovingTicker] = useState("");

  const loadPrices = useCallback(async (watchlistItems) => {
    if (!watchlistItems.length) {
      setPrices({});
      return;
    }
    const settled = await Promise.allSettled(
      watchlistItems.map((item) => api.getPrice(item.ticker))
    );
    const nextPrices = {};
    settled.forEach((result, idx) => {
      const ticker = watchlistItems[idx].ticker;
      nextPrices[ticker] =
        result.status === "fulfilled" ? result.value.current_price : null;
    });
    setPrices(nextPrices);
  }, []);

  const loadWatchlist = useCallback(async () => {
    if (!token) return;
    setLoading(true);
    setError("");
    try {
      const data = await api.getWatchlist(token);
      setItems(data);
      await loadPrices(data);
    } catch (err) {
      setError(err.message || "Failed to load watchlist");
    } finally {
      setLoading(false);
    }
  }, [token, loadPrices]);

  useEffect(() => {
    loadWatchlist();
  }, [loadWatchlist]);

  async function handleAdd(event) {
    event.preventDefault();
    const clean = newTicker.trim().toUpperCase();
    if (!clean) return;

    setAdding(true);
    setFormError("");
    try {
      const created = await api.addToWatchlist(token, clean);
      setItems((prev) => [created, ...prev]);
      setNewTicker("");

      try {
        const priceData = await api.getPrice(created.ticker);
        setPrices((prev) => ({
          ...prev,
          [created.ticker]: priceData.current_price,
        }));
      } catch {
        setPrices((prev) => ({ ...prev, [created.ticker]: null }));
      }
    } catch (err) {
      setFormError(err.message || "Could not add ticker");
    } finally {
      setAdding(false);
    }
  }

  async function handleRemove(ticker) {
    setRemovingTicker(ticker);
    setError("");
    try {
      await api.removeFromWatchlist(token, ticker);
      setItems((prev) => prev.filter((item) => item.ticker !== ticker));
    } catch (err) {
      setError(err.message || "Failed to remove ticker");
    } finally {
      setRemovingTicker("");
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Watchlist</h1>
          <p className="page-subtitle">
            Track symbols and jump straight to live charts &amp; orders
          </p>
        </div>

        <button
          type="button"
          className="btn"
          onClick={loadWatchlist}
          disabled={loading}
        >
          <RefreshCw size={15} />
          {loading ? "Refreshing..." : "Refresh Quotes"}
        </button>
      </div>

      <div className="card" style={{ marginBottom: 16 }}>
        <form
          onSubmit={handleAdd}
          style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "center" }}
        >
          <input
            className="input"
            style={{ maxWidth: 260 }}
            type="text"
            value={newTicker}
            onChange={(e) => setNewTicker(e.target.value)}
            placeholder="Add symbol (e.g. NVDA, MSFT)"
            maxLength={20}
            required
          />
          <button type="submit" className="btn btn-primary" disabled={adding}>
            <Plus size={16} />
            {adding ? "Adding..." : "Add Ticker"}
          </button>
        </form>
        {formError && (
          <div className="error-banner" style={{ marginTop: 12 }}>
            {formError}
          </div>
        )}
      </div>

      {error && (
        <div className="error-banner" style={{ marginBottom: 16 }}>
          {error}
        </div>
      )}

      <div className="card">
        {loading && items.length === 0 ? (
          <p className="text-muted">Loading watchlist...</p>
        ) : items.length === 0 ? (
          <p className="text-muted" style={{ fontSize: "0.92rem" }}>
            Your watchlist is empty. Add a symbol above or click the star icon
            on any stock&apos;s Trade page.
          </p>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Ticker</th>
                  <th className="align-right">Latest Price</th>
                  <th>Added</th>
                  <th className="align-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {items.map((item) => {
                  const livePrice = prices[item.ticker];
                  return (
                    <tr key={item.id}>
                      <td>
                        <Link to={`/trade/${item.ticker}`} className="ticker-link">
                          {item.ticker}
                        </Link>
                      </td>
                      <td className="align-right num">
                        {livePrice === undefined
                          ? "..."
                          : livePrice === null
                          ? "Unavailable"
                          : formatPrice(livePrice)}
                      </td>
                      <td className="text-muted">
                        {formatDateTime(item.created_at)}
                      </td>
                      <td className="align-right">
                        <div style={{ display: "inline-flex", gap: 8 }}>
                          <Link
                            to={`/trade/${item.ticker}`}
                            className="btn"
                            style={{ padding: "6px 10px", fontSize: "0.82rem" }}
                          >
                            Trade
                          </Link>
                          <button
                            type="button"
                            className="btn btn-ghost"
                            style={{ padding: "6px 10px", color: "#fca5a5" }}
                            onClick={() => handleRemove(item.ticker)}
                            disabled={removingTicker === item.ticker}
                            aria-label={`Remove ${item.ticker}`}
                          >
                            <Trash2 size={15} />
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}