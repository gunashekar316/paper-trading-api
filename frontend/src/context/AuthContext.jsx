import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, setUnauthorizedHandler } from "../api/client";

const TOKEN_STORAGE_KEY = "paper_trading_token";
const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() =>
    localStorage.getItem(TOKEN_STORAGE_KEY)
  );
  const [user, setUser] = useState(null);
  const [isLoading, setIsLoading] = useState(() => Boolean(token));

  const logout = useCallback(() => {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    setToken(null);
    setUser(null);
    setIsLoading(false);
  }, []);

  useEffect(() => {
    setUnauthorizedHandler(logout);
    return () => setUnauthorizedHandler(null);
  }, [logout]);

  const refreshUser = useCallback(async (activeToken) => {
    const jwt = activeToken ?? token;
    if (!jwt) {
      setUser(null);
      setIsLoading(false);
      return null;
    }
    const portfolio = await api.getPortfolio(jwt);
    setUser({
      username: portfolio.username,
      cashBalance: portfolio.cash_balance,
    });
    return portfolio;
  }, [token]);

  useEffect(() => {
    let cancelled = false;
    if (!token) {
      setIsLoading(false);
      return undefined;
    }

    setIsLoading(true);
    api
      .getPortfolio(token)
      .then((portfolio) => {
        if (!cancelled) {
          setUser({
            username: portfolio.username,
            cashBalance: portfolio.cash_balance,
          });
        }
      })
      .catch(() => {
        if (!cancelled) {
          logout();
        }
      })
      .finally(() => {
        if (!cancelled) {
          setIsLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [token, logout]);

  const login = useCallback(async (username, password) => {
    const data = await api.login(username, password);
    localStorage.setItem(TOKEN_STORAGE_KEY, data.access_token);
    setToken(data.access_token);
    const portfolio = await api.getPortfolio(data.access_token);
    setUser({
      username: portfolio.username,
      cashBalance: portfolio.cash_balance,
    });
  }, []);

  const signup = useCallback(
    async (username, password) => {
      await api.signup(username, password);
      await login(username, password);
    },
    [login]
  );

  return (
    <AuthContext.Provider
      value={{
        token,
        user,
        isAuthenticated: Boolean(token && user),
        isLoading,
        login,
        signup,
        logout,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used inside an AuthProvider");
  }
  return context;
}