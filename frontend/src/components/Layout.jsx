import { useEffect, useRef, useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Bookmark,
  CandlestickChart,
  History,
  LayoutDashboard,
  LogOut,
  Search,
  TrendingUp,
} from "lucide-react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { formatCurrency } from "../utils/format";

export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const [query, setQuery] = useState("");
  const [results, setResults] = useState([]);
  const [searching, setSearching] = useState(false);
  const [open, setOpen] = useState(false);
  const searchRef = useRef(null);

  useEffect(() => {
    function handleClickOutside(event) {
      if (searchRef.current && !searchRef.current.contains(event.target)) {
        setOpen(false);
      }
    }
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  useEffect(() => {
    const trimmed = query.trim();
    if (!trimmed) {
      setResults([]);
      setSearching(false);
      return undefined;
    }

    let cancelled = false;
    setSearching(true);

    const timer = setTimeout(async () => {
      try {
        const data = await api.searchStocks(trimmed, 8);
        if (!cancelled) {
          setResults(data);
          setOpen(true);
        }
      } catch {
        if (!cancelled) {
          setResults([]);
        }
      } finally {
        if (!cancelled) {
          setSearching(false);
        }
      }
    }, 300);

    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [query]);

  function goToTicker(ticker) {
    const clean = ticker.trim().toUpperCase();
    if (!clean) return;
    setQuery("");
    setResults([]);
    setOpen(false);
    navigate(`/trade/${clean}`);
  }

  function handleSearchSubmit(event) {
    event.preventDefault();
    if (results.length > 0) {
      goToTicker(results[0].ticker);
    } else {
      goToTicker(query);
    }
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div>
          <div className="brand">
            <span className="brand-badge">
              <TrendingUp size={17} />
            </span>
            <span>PaperDesk</span>
          </div>

          <nav className="nav-list">
            <NavLink to="/" end className="nav-link">
              <LayoutDashboard size={17} />
              Dashboard
            </NavLink>
            <NavLink to="/trade/AAPL" className="nav-link">
              <CandlestickChart size={17} />
              Trade
            </NavLink>
            <NavLink to="/watchlist" className="nav-link">
              <Bookmark size={17} />
              Watchlist
            </NavLink>
            <NavLink to="/history" className="nav-link">
              <History size={17} />
              History
            </NavLink>
          </nav>
        </div>

        <div className="sidebar-footer">
          <div className="user-chip">
            <div className="user-chip-name">{user?.username}</div>
            <div className="user-chip-cash num">
              Cash: {formatCurrency(user?.cashBalance)}
            </div>
          </div>
          <button type="button" className="btn btn-ghost" onClick={logout}>
            <LogOut size={16} />
            Logout
          </button>
        </div>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <form
            className="search-wrapper"
            ref={searchRef}
            onSubmit={handleSearchSubmit}
          >
            <div className="search-input-box">
              <Search size={16} className="text-muted" />
              <input
                className="search-input"
                type="text"
                value={query}
                onFocus={() => results.length > 0 && setOpen(true)}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search stock symbol or company (e.g. AAPL, Tesla)..."
              />
            </div>

            {open && (searching || results.length > 0) && (
              <div className="search-dropdown">
                {searching && (
                  <div className="text-muted" style={{ padding: "10px 14px", fontSize: "0.86rem" }}>
                    Searching...
                  </div>
                )}
                {!searching &&
                  results.map((item) => (
                    <button
                      key={item.ticker}
                      type="button"
                      className="search-item"
                      onClick={() => goToTicker(item.ticker)}
                    >
                      <div>
                        <div style={{ fontWeight: 600 }}>{item.ticker}</div>
                        <div className="text-muted" style={{ fontSize: "0.8rem" }}>
                          {item.name}
                        </div>
                      </div>
                      <span className="text-muted" style={{ fontSize: "0.78rem" }}>
                        {item.exchange || item.quote_type || ""}
                      </span>
                    </button>
                  ))}
              </div>
            )}
          </form>
        </header>

        <main className="content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}