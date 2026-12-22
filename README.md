# Paper Trading Platform

A full-stack simulated stock trading application built with **FastAPI**, **PostgreSQL**, and **React**. Users can register, authenticate with JWTs, search stocks, maintain watchlists, inspect interactive OHLCV price charts, execute atomic paper trades, track holdings, and monitor realized and unrealized P&L.

The project is built as an SDE portfolio project featuring PostgreSQL persistence, Alembic migrations, row-locked financial transactions, automated backend tests (including concurrency tests), and a dark-theme React trading interface.

## Live Demo

- **Web App (Vercel):** https://paper-trading-api-three.vercel.app
- **Interactive API Docs (Render):** https://paper-trading-api-p8d3.onrender.com/docs
- **Health Check:** https://paper-trading-api-p8d3.onrender.com/health

> Note: The backend runs on Render's free tier and spins down after 15 minutes of inactivity, so the first request after idle takes ~30–50 seconds to wake up.

## Features

### Backend (FastAPI + PostgreSQL)

- User registration, bcrypt password hashing, and `is_active` soft-deactivation support
- JWT authentication and authorization (`sub` identity derived strictly from validated tokens)
- PostgreSQL-backed user portfolios with `Decimal` precision
- Atomic buy and sell paper trades with PostgreSQL row locks (`SELECT ... FOR UPDATE`)
- Cash-balance, share-quantity, and minimum trade-total (`$0.01`) validation
- Weighted-average holding cost basis
- Immutable trade ledger (`ON DELETE RESTRICT` protects trades against user deletion) with pagination
- Realized and unrealized P&L calculation
- User-private watchlists
- Stock symbol search, live quotes, and historical OHLCV data (`yfinance`)
- Database readiness health check (`GET /health`)
- Request timing logs, safe unhandled `500` JSON responses, and configurable CORS
- Automated pytest suite (mocked market data, P&L edge cases, and multi-threaded concurrency tests)
- Docker Compose local environment and GitHub Actions CI

### Frontend (React + Vite)

- Dark trading terminal interface with responsive sidebar navigation and debounced global stock search
- Login and signup flows with automatic JWT session restoration and expiry handling
- Portfolio dashboard with Net Liquidation Value, Buying Power, Unrealized/Realized P&L, allocation breakdown bar, open holdings, and recent activity
- Trade workspace with interactive OHLCV Candlestick/Area + Volume charts (`5D`–`5Y`, `1d`/`1wk`/`1mo`) and a live Market Buy/Sell order ticket
- Watchlist manager with parallel quote loading and quick navigation to charts
- Paginated trade history ledger

## Tech Stack

| Area | Technology |
|---|---|
| Backend API | FastAPI (Python 3.13) |
| ORM & Migrations | SQLAlchemy, Alembic |
| Database | PostgreSQL 16 |
| Authentication | JWT (`python-jose`), `bcrypt` |
| Market Data | `yfinance` |
| Backend Testing | `pytest`, FastAPI `TestClient` |
| Frontend | React 19, Vite, React Router |
| Charts & Icons | TradingView `lightweight-charts`, `lucide-react` |
| Containers & CI | Docker, Docker Compose, GitHub Actions |
| Hosting | Vercel (Frontend), Render (API), Neon (PostgreSQL) |

## Architecture

```text
paper-trading-api/
├── main.py               FastAPI app, CORS, request logging, error handler
├── routers/              HTTP routes (auth, health, market_data, portfolio, trades, watchlists)
├── dependencies.py       JWT-authenticated active user dependency
├── services/             Trading, P&L, watchlist, and market-data business logic
├── models.py             SQLAlchemy database models & constraints
├── schemas.py            Pydantic request and response contracts
├── database.py           PostgreSQL engine and session dependency
├── auth.py               Password hashing and UTC JWT helpers
├── migrations/           Alembic schema migrations
├── tests/                Automated pytest suite (unit, integration, concurrency)
├── Dockerfile            Production API container (runs migrations + Uvicorn)
├── docker-compose.yml    Local API + PostgreSQL stack
└── frontend/             React + Vite SPA
    ├── vercel.json       SPA rewrite rules for client-side routes
    └── src/
        ├── api/          Fetch client, error normalization, auth expiry hook
        ├── context/      JWT session & user cash state (AuthContext)
        ├── components/   App shell, shared auth form, Lightweight Charts wrapper
        ├── pages/        Dashboard, Trade & Chart, Watchlist, History, Login/Signup
        └── utils/        Currency, price, quantity, and date formatters
```

The backend keeps responsibilities separate:

```text
Router     → validates HTTP input and returns API responses
Dependency → validates JWT and active user identity
Service    → applies financial rules and database transactions
Model      → defines PostgreSQL tables and constraints
```

## Financial Rules

### Buy orders

1. Resolves the authenticated user from the JWT.
2. Fetches the current market price.
3. Validates that the rounded trade total is at least `$0.01` and checks available cash.
4. Locks the user and holding rows in PostgreSQL.
5. Decreases cash.
6. Creates or updates the holding and recalculates weighted-average cost.
7. Stores an immutable `BUY` trade record and commits atomically.

### Sell orders

1. Resolves the authenticated user from the JWT.
2. Fetches the current market price.
3. Validates that the rounded trade total is at least `$0.01` and checks that the user owns enough shares.
4. Credits sale proceeds to cash.
5. Reduces or removes the holding while preserving average cost for remaining shares.
6. Stores an immutable `SELL` trade record and commits atomically.

### Precision

```text
Trade price and average cost → 4 decimal places
Holding quantity             → 6 decimal places
Cash, trade total, and P&L   → 2 decimal places
```

All financial calculations use Python `Decimal`, not binary floating-point arithmetic.

## API Endpoints

### Health

| Method | Endpoint | Description | Auth |
|---|---|---|---|
| GET | `/health` | Check API and PostgreSQL readiness | No |

### Authentication

| Method | Endpoint | Description | Auth |
|---|---|---|---|
| POST | `/signup` | Register a user with `$100,000.00` paper cash | No |
| POST | `/login` | Receive a JWT access token (`OAuth2` form) | No |

### Market Data

| Method | Endpoint | Description | Auth |
|---|---|---|---|
| GET | `/price/{ticker}` | Get the latest market price | No |
| GET | `/stocks/search?query=apple&limit=10` | Search stock symbols and companies | No |
| GET | `/stocks/{ticker}/history?period=1mo&interval=1d` | Get historical OHLCV chart data | No |

Supported history periods: `5d, 1mo, 3mo, 6mo, 1y, 2y, 5y`  
Supported intervals: `1d, 1wk, 1mo`

### Trading and Portfolio

| Method | Endpoint | Description | Auth |
|---|---|---|---|
| POST | `/buy` | Execute a paper buy order | Yes |
| POST | `/sell` | Execute a paper sell order | Yes |
| GET | `/portfolio` | View cash balance and current holdings | Yes |
| GET | `/portfolio/summary` | View market value and P&L summary | Yes |
| GET | `/trades?offset=0&limit=20` | View paginated trade history | Yes |

### Watchlists

| Method | Endpoint | Description | Auth |
|---|---|---|---|
| POST | `/watchlists` | Add a ticker to a watchlist | Yes |
| GET | `/watchlists` | List the current user's watchlist | Yes |
| DELETE | `/watchlists/{ticker}` | Remove a ticker from a watchlist | Yes |

## Example Buy Request

Authenticate through `/login`, then send the returned token as a Bearer token.

```json
{
  "ticker": "AAPL",
  "quantity": "2"
}
```

The client never sends a `user_id`. The API derives ownership from the validated JWT.

## Local Setup

### Prerequisites

- Python 3.13 or later
- PostgreSQL 16 (or Docker)
- Node.js 20+ and npm (for the React frontend)

### 1. Clone the repository

```bash
git clone https://github.com/gunashekar316/paper-trading-api.git
cd paper-trading-api
```

### 2. Create and activate a virtual environment

Git Bash:

```bash
python -m venv .venv
source .venv/Scripts/activate
```

PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install backend dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Create PostgreSQL databases

Create two separate databases:

```text
paper_trading
paper_trading_test
```

The test database must be separate because the test suite drops and recreates tables on each run.

### 5. Configure environment variables

Copy `.env.example` to `.env` and fill in your local values:

```text
DATABASE_URL
TEST_DATABASE_URL
SECRET_KEY
CORS_ORIGINS        # optional; defaults to http://localhost:5173,http://127.0.0.1:5173
```

Do not commit `.env`.

### 6. Run database migrations

```bash
python -m alembic upgrade head
```

### 7. Start the backend API

```bash
python -m uvicorn main:app --reload
```

Open interactive Swagger documentation:

```text
http://127.0.0.1:8000/docs
```

## Running the Frontend

In a second terminal:

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Open the web app:

```text
http://localhost:5173
```

Frontend lint and production build checks:

```bash
npm run lint
npm run build
```

## Running Backend Tests

Run the automated test suite from the repository root:

```bash
python -m pytest -v
```

`tests/conftest.py` verifies that `TEST_DATABASE_URL` targets a test database before recreating tables, so tests do not touch your development database. Market data calls are mocked during tests so the suite runs fast and offline.

## Running Backend with Docker

Create a local `.env` file from `.env.example` and provide values for:

```text
POSTGRES_USER
POSTGRES_PASSWORD
POSTGRES_DB
SECRET_KEY
```

Start the API and PostgreSQL:

```bash
docker compose up --build
```

Stop containers while preserving Docker database data:

```bash
docker compose down
```

Delete containers and the Docker PostgreSQL volume:

```bash
docker compose down -v
```

Warning: `docker compose down -v` permanently deletes only the Docker database volume.

## Deployment

The application is deployed as three services:

- **Database (Neon):** Managed PostgreSQL 16. `database.py` normalizes `postgres://` and `postgresql://` URLs to `postgresql+psycopg://` for `psycopg` v3 and uses `pool_pre_ping=True`.
- **Backend (Render Docker Web Service):** Builds from `Dockerfile`, runs `alembic upgrade head` on startup, listens on `${PORT:-8000}`, and uses `/health` for readiness checks. Configured with `DATABASE_URL`, `SECRET_KEY`, and `CORS_ORIGINS`.
- **Frontend (Vercel):** Deployed from `frontend/` with `VITE_API_BASE_URL` pointing to the Render API URL and `frontend/vercel.json` handling SPA route rewrites.

## Security Notes

- Passwords are hashed with `bcrypt` before storage.
- JWT secrets are loaded from environment variables and tokens use timezone-aware UTC expiration.
- `.env` and `frontend/.env` are excluded from Git.
- Private endpoints derive the active user from the JWT and reject deactivated (`is_active = False`) accounts.
- Clients cannot supply or spoof another user's `user_id`.
- `CORS_ORIGINS` restricts cross-origin browser access.
- Unhandled server errors return generic JSON responses without exposing stack traces.
- PostgreSQL `CHECK`, `UNIQUE`, and `ON DELETE RESTRICT` constraints protect balances, holdings, watchlists, and immutable trade history.
- Row-level locks (`with_for_update()`) prevent concurrent overspending and overselling.

## Current Status

The full-stack Paper Trading Platform (FastAPI backend, PostgreSQL + Alembic migrations, React frontend, OHLCV charts, and automated backend tests) is complete and deployed live on **Vercel + Render + Neon**.

Planned future enhancements:

- Frontend automated tests (Vitest + React Testing Library)
- Optional `/api/v1` API versioning
- Quote caching for large multi-holding portfolios