import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { RefreshCw, Star } from "lucide-react";
import { api } from "../api/client";
import PriceChart from "../components/PriceChart";
import { useAuth } from "../context/AuthContext";
import {
  formatCurrency,
  formatPrice,
  formatQuantity,
  formatSignedCurrency,
  toNumber,
} from "../utils/format";

const PERIODS = ["5d", "1mo", "3mo", "6mo", "1y", "2y", "5y"];
const INTERVALS = ["1d", "1wk", "1mo"];

export default function TradePage() {
  const { ticker: rawTicker } = useParams();
  const ticker = (rawTicker || "AAPL").trim().toUpperCase();
  const { token, refreshUser } = useAuth();

  const [price, setPrice] = useState(null);
  const [portfolio, setPortfolio] = useState(null);
  const [watchlist, setWatchlist] = useState([]);
  const [historyPoints, setHistoryPoints] = useState([]);

  const [period, setPeriod] = useState("1mo");
  const [interval, setInterval] = useState("1d");
  const [chartType, setChartType] = useState("candles");

  const [loadingQuote, setLoadingQuote] = useState(true);
  const [loadingHistory, setLoadingHistory] = useState(true);
  const [quoteError, setQuoteError] = useState("");
  const [historyError, setHistoryError] = useState("");

  const [side, setSide] = useState("BUY");
  const [quantity, setQuantity] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [orderError, setOrderError] = useState("");
  const [orderSuccess, setOrderSuccess] = useState("");
  const [togglingWatchlist, setTogglingWatchlist] = useState(false);

  const loadAccountAndQuote = useCallback(async () => {
    if (!token) return;
    setLoadingQuote(true);
    setQuoteError("");
    try {
      const [priceData, portfolioData, watchlistData] = await Promise.all([
        api.getPrice(ticker),
        api.getPortfolio(token),
        api.getWatchlist(token),
      ]);
      setPrice(priceData.current_price);
      setPortfolio(portfolioData);
      setWatchlist(watchlistData);
    } catch (err) {
      setQuoteError(err.message || "Unable to load ticker price");
    } finally {
      setLoadingQuote(false);
    }
  }, [token, ticker]);

  useEffect(() => {
    setOrderError("");
    setOrderSuccess("");
    setQuantity("");
    loadAccountAndQuote();
  }, [loadAccountAndQuote]);

  useEffect(() => {
    let cancelled = false;
    setLoadingHistory(true);
    setHistoryError("");

    api
      .getHistory(ticker, period, interval)
      .then((data) => {
        if (!cancelled) {
          setHistoryPoints(data.points || []);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setHistoryPoints([]);
          setHistoryError(err.message || "Historical chart unavailable");
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoadingHistory(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [ticker, period, interval]);

  const holding = portfolio?.holdings?.find((item) => item.ticker === ticker);
  const ownedShares = toNumber(holding?.quantity);
  const avgCost = toNumber(holding?.average_cost);
  const currentPriceNum = toNumber(price);
  const cashBalanceNum = toNumber(portfolio?.cash_balance);
  const isWatched = watchlist.some((item) => item.ticker === ticker);

  const qtyNum = toNumber(quantity);
  const estimatedTotal = qtyNum > 0 && currentPriceNum > 0 ? qtyNum * currentPriceNum : 0;

  const unrealizedPnl =
    holding && currentPriceNum > 0
      ? (currentPriceNum - avgCost) * ownedShares
      : 0;

  async function handleToggleWatchlist() {
    setTogglingWatchlist(true);
    setOrderError("");
    try {
      if (isWatched) {
        await api.removeFromWatchlist(token, ticker);
        setWatchlist((prev) => prev.filter((item) => item.ticker !== ticker));
      } else {
        const added = await api.addToWatchlist(token, ticker);
        setWatchlist((prev) => [added, ...prev]);
      }
    } catch (err) {
      setOrderError(err.message || "Failed to update watchlist");
    } finally {
      setTogglingWatchlist(false);
    }
  }

  async function handleSubmitOrder(event) {
    event.preventDefault();
    setOrderError("");
    setOrderSuccess("");
    setSubmitting(true);

    try {
      const cleanQty = quantity.trim();
      const result =
        side === "BUY"
          ? await api.buy(token, ticker, cleanQty)
          : await api.sell(token, ticker, cleanQty);

      setOrderSuccess(
        `${result.side === "BUY" ? "Bought" : "Sold"} ${formatQuantity(
          result.quantity
        )} ${result.ticker} @ ${formatPrice(result.price)} (${formatCurrency(
          result.total
        )})`
      );
      setQuantity("");
      await Promise.all([loadAccountAndQuote(), refreshUser()]);
    } catch (err) {
      setOrderError(err.message || "Order failed");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
            <h1 className="page-title">{ticker}</h1>
            <span className="num" style={{ fontSize: "1.35rem", fontWeight: 700 }}>
              {loadingQuote ? "..." : price ? formatPrice(price) : "—"}
            </span>
          </div>
          <p className="page-subtitle">
            Live market quote &amp; historical OHLCV chart
          </p>
        </div>

        <div style={{ display: "flex", gap: 10 }}>
          <button
            type="button"
            className="btn"
            onClick={handleToggleWatchlist}
            disabled={togglingWatchlist}
          >
            <Star
              size={15}
              fill={isWatched ? "#f59e0b" : "none"}
              color={isWatched ? "#f59e0b" : "currentColor"}
            />
            {isWatched ? "Watching" : "Add to Watchlist"}
          </button>
          <button
            type="button"
            className="btn"
            onClick={loadAccountAndQuote}
            disabled={loadingQuote}
          >
            <RefreshCw size={15} />
            Refresh Quote
          </button>
        </div>
      </div>

      {quoteError && (
        <div className="error-banner" style={{ marginBottom: 16 }}>
          {quoteError}
        </div>
      )}

      <div className="trade-grid">
        <div className="card">
          <div className="chart-toolbar">
            <div className="pill-group">
              {PERIODS.map((p) => (
                <button
                  key={p}
                  type="button"
                  className={`pill-btn ${period === p ? "active" : ""}`}
                  onClick={() => setPeriod(p)}
                >
                  {p.toUpperCase()}
                </button>
              ))}
            </div>

            <div style={{ display: "flex", gap: 8 }}>
              <div className="pill-group">
                {INTERVALS.map((iv) => (
                  <button
                    key={iv}
                    type="button"
                    className={`pill-btn ${interval === iv ? "active" : ""}`}
                    onClick={() => setInterval(iv)}
                  >
                    {iv}
                  </button>
                ))}
              </div>

              <div className="pill-group">
                <button
                  type="button"
                  className={`pill-btn ${chartType === "candles" ? "active" : ""}`}
                  onClick={() => setChartType("candles")}
                >
                  Candles
                </button>
                <button
                  type="button"
                  className={`pill-btn ${chartType === "area" ? "active" : ""}`}
                  onClick={() => setChartType("area")}
                >
                  Area
                </button>
              </div>
            </div>
          </div>

          {loadingHistory ? (
            <div
              className="text-muted"
              style={{ height: 360, display: "grid", placeItems: "center" }}
            >
              Loading historical chart...
            </div>
          ) : historyError ? (
            <div
              className="error-banner"
              style={{ marginTop: 12 }}
            >
              {historyError}
            </div>
          ) : (
            <PriceChart points={historyPoints} chartType={chartType} />
          )}
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
          <div className="card">
            <div className="order-tabs">
              <button
                type="button"
                className={`order-tab ${side === "BUY" ? "active-buy" : ""}`}
                onClick={() => {
                  setSide("BUY");
                  setOrderError("");
                  setOrderSuccess("");
                }}
              >
                Buy {ticker}
              </button>
              <button
                type="button"
                className={`order-tab ${side === "SELL" ? "active-sell" : ""}`}
                onClick={() => {
                  setSide("SELL");
                  setOrderError("");
                  setOrderSuccess("");
                }}
              >
                Sell {ticker}
              </button>
            </div>

            {orderError && (
              <div className="error-banner" style={{ marginBottom: 12 }}>
                {orderError}
              </div>
            )}
            {orderSuccess && (
              <div className="success-banner" style={{ marginBottom: 12 }}>
                {orderSuccess}
              </div>
            )}

            <form className="auth-form" onSubmit={handleSubmitOrder}>
              <div className="order-summary-row">
                <span className="text-muted">Order Type</span>
                <span style={{ fontWeight: 600 }}>Market (Live Price)</span>
              </div>

              <label className="field">
                <div style={{ display: "flex", justifyContent: "space-between" }}>
                  <span className="field-label">Shares</span>
                  {side === "SELL" && ownedShares > 0 && (
                    <button
                      type="button"
                      className="pill-btn"
                      style={{ padding: "0 6px" }}
                      onClick={() => setQuantity(String(holding.quantity))}
                    >
                      Max ({formatQuantity(ownedShares)})
                    </button>
                  )}
                </div>
                <input
                  className="input num"
                  type="number"
                  step="any"
                  min="0.000001"
                  required
                  value={quantity}
                  onChange={(e) => setQuantity(e.target.value)}
                  placeholder="e.g. 2 or 0.5"
                />
              </label>

              <div style={{ borderTop: "1px solid var(--border-subtle)", paddingTop: 8 }}>
                <div className="order-summary-row">
                  <span className="text-muted">Market Price</span>
                  <span className="num">
                    {price ? formatPrice(price) : "—"}
                  </span>
                </div>
                <div className="order-summary-row">
                  <span className="text-muted">Estimated Total</span>
                  <span className="num" style={{ fontWeight: 700 }}>
                    {formatCurrency(estimatedTotal)}
                  </span>
                </div>
                <div className="order-summary-row">
                  <span className="text-muted">
                    {side === "BUY" ? "Available Cash" : "Owned Shares"}
                  </span>
                  <span className="num">
                    {side === "BUY"
                      ? formatCurrency(cashBalanceNum)
                      : formatQuantity(ownedShares)}
                  </span>
                </div>
              </div>

              <button
                type="submit"
                className={`btn ${side === "BUY" ? "btn-buy" : "btn-sell"}`}
                disabled={submitting || !price}
              >
                {submitting
                  ? "Executing..."
                  : `${side === "BUY" ? "Buy" : "Sell"} ${ticker}`}
              </button>
            </form>
          </div>

          {holding && (
            <div className="card">
              <h3 className="section-title" style={{ marginBottom: 10 }}>
                Your {ticker} Position
              </h3>
              <div className="order-summary-row">
                <span className="text-muted">Shares</span>
                <span className="num">{formatQuantity(holding.quantity)}</span>
              </div>
              <div className="order-summary-row">
                <span className="text-muted">Average Cost</span>
                <span className="num">{formatPrice(holding.average_cost)}</span>
              </div>
              <div className="order-summary-row">
                <span className="text-muted">Unrealized P&amp;L</span>
                <span
                  className={`num ${
                    unrealizedPnl > 0
                      ? "text-green"
                      : unrealizedPnl < 0
                      ? "text-red"
                      : ""
                  }`}
                >
                  {formatSignedCurrency(unrealizedPnl)}
                </span>
              </div>
            </div>
          )}

          {watchlist.length > 0 && (
            <div className="card">
              <div className="section-head" style={{ marginBottom: 10 }}>
                <h3 className="section-title">Watchlist Quick Switch</h3>
                <Link to="/watchlist" className="ticker-link" style={{ fontSize: "0.82rem" }}>
                  Manage
                </Link>
              </div>
              <div className="watchlist-chips">
                {watchlist.map((item) => (
                  <Link
                    key={item.id}
                    to={`/trade/${item.ticker}`}
                    className={`chip-link ${item.ticker === ticker ? "active" : ""}`}
                  >
                    {item.ticker}
                  </Link>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}