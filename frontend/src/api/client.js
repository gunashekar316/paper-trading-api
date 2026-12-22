const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

let unauthorizedHandler = null;

export function setUnauthorizedHandler(handler) {
  unauthorizedHandler = handler;
}

function extractErrorMessage(payload, fallbackStatus) {
  if (!payload) {
    return `Request failed (${fallbackStatus})`;
  }
  if (typeof payload.detail === "string") {
    return payload.detail;
  }
  if (Array.isArray(payload.detail) && payload.detail.length > 0) {
    return payload.detail
      .map((item) => item?.msg || "Invalid input")
      .join(", ");
  }
  return `Request failed (${fallbackStatus})`;
}

async function request(path, options = {}) {
  const { token, headers = {}, body, ...rest } = options;

  const finalHeaders = { ...headers };
  if (token) {
    finalHeaders.Authorization = `Bearer ${token}`;
  }

  let finalBody = body;
  if (body && !(body instanceof URLSearchParams) && typeof body === "object") {
    finalHeaders["Content-Type"] = "application/json";
    finalBody = JSON.stringify(body);
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...rest,
    headers: finalHeaders,
    body: finalBody,
  });

  if (response.status === 204) {
    return null;
  }

  let payload = null;
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    payload = await response.json();
  }

  if (!response.ok) {
    if (token && (response.status === 401 || response.status === 403) && unauthorizedHandler) {
      unauthorizedHandler();
    }
    throw new ApiError(
      extractErrorMessage(payload, response.status),
      response.status
    );
  }

  return payload;
}

export const api = {
  health: () => request("/health"),

  signup: (username, password) =>
    request("/signup", {
      method: "POST",
      body: { username, password },
    }),

  login: (username, password) => {
    const form = new URLSearchParams();
    form.set("username", username);
    form.set("password", password);
    return request("/login", {
      method: "POST",
      body: form,
    });
  },

  getPortfolio: (token) => request("/portfolio", { token }),
  getPortfolioSummary: (token) => request("/portfolio/summary", { token }),

  buy: (token, ticker, quantity) =>
    request("/buy", {
      method: "POST",
      token,
      body: { ticker, quantity },
    }),

  sell: (token, ticker, quantity) =>
    request("/sell", {
      method: "POST",
      token,
      body: { ticker, quantity },
    }),

  getTrades: (token, offset = 0, limit = 20) =>
    request(`/trades?offset=${offset}&limit=${limit}`, { token }),

  getWatchlist: (token) => request("/watchlists", { token }),
  addToWatchlist: (token, ticker) =>
    request("/watchlists", {
      method: "POST",
      token,
      body: { ticker },
    }),
  removeFromWatchlist: (token, ticker) =>
    request(`/watchlists/${encodeURIComponent(ticker)}`, {
      method: "DELETE",
      token,
    }),

  getPrice: (ticker) => request(`/price/${encodeURIComponent(ticker)}`),
  searchStocks: (query, limit = 10) =>
    request(
      `/stocks/search?query=${encodeURIComponent(query)}&limit=${limit}`
    ),
  getHistory: (ticker, period = "1mo", interval = "1d") =>
    request(
      `/stocks/${encodeURIComponent(ticker)}/history?period=${period}&interval=${interval}`
    ),
};