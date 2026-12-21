# Paper Trading API

A backend API for simulated stock trading. Users can register, authenticate with JWTs, search stocks, maintain watchlists, execute paper trades, track holdings, and view portfolio P&L using live market data.

The project is built as an SDE internship portfolio project with PostgreSQL persistence, Alembic migrations, layered FastAPI architecture, and automated tests.

## Features

- User registration and bcrypt password hashing
- JWT authentication and authorization
- PostgreSQL-backed user portfolios
- Buy and sell paper trades
- Cash-balance, share-quantity, and minimum trade-total (`$0.01`) validation
- Atomic trade execution with PostgreSQL row locks
- Weighted-average holding cost basis
- Immutable trade history with pagination
- Realized and unrealized P&L
- User-private watchlists
- Stock symbol search
- Current stock-price lookup
- Historical OHLCV price data for charts
- Database readiness health check (`GET /health`)
- Request timing logs, safe unhandled error responses, and configurable CORS
- Automated API tests using pytest and mocked market data
- Docker Compose local environment and GitHub Actions CI

## Tech Stack

| Area | Technology |
|---|---|
| API framework | FastAPI |
| Language | Python |
| ORM | SQLAlchemy |
| Database | PostgreSQL |
| Migrations | Alembic |
| Authentication | JWT with python-jose |
| Password hashing | bcrypt |
| Market data | yfinance |
| Testing | pytest and FastAPI TestClient |

## Architecture

```text
main.py
├── routers/          HTTP routes and request handling
├── dependencies.py   JWT-authenticated user dependency
├── services/         Trading, P&L, and market-data business logic
├── models.py         SQLAlchemy database models
├── schemas.py        Pydantic request and response contracts
├── database.py       PostgreSQL engine and session dependency
├── auth.py           Password hashing and JWT helpers
└── tests/            Automated test suite
```

The application keeps responsibilities separate:

```text
Router
→ validates HTTP input and returns API responses

Dependency
→ validates JWT and identifies the current user

Service
→ applies financial rules and database transactions

Model
→ defines PostgreSQL tables and constraints
```

## Financial Rules

### Buy orders

A buy order:

1. Gets the authenticated user from the JWT.
2. Fetches the current market price.
3. Validates that the rounded trade total is at least `$0.01` and checks available cash.
4. Locks the user and holding rows in PostgreSQL.
5. Decreases cash.
6. Creates or updates the holding.
7. Recalculates weighted-average cost.
8. Stores an immutable `BUY` trade record.
9. Commits all changes atomically.

### Sell orders

A sell order:

1. Gets the authenticated user from the JWT.
2. Fetches the current market price.
3. Validates that the rounded trade total is at least `$0.01` and checks that the user owns enough shares.
4. Credits sale proceeds to cash.
5. Reduces or removes the holding.
6. Preserves average cost for remaining shares.
7. Stores an immutable `SELL` trade record.
8. Commits all changes atomically.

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
| POST | `/signup` | Register a user with $100,000 paper cash | No |
| POST | `/login` | Receive a JWT access token | No |

### Market Data

| Method | Endpoint | Description | Auth |
|---|---|---|---|
| GET | `/price/{ticker}` | Get the latest market price | No |
| GET | `/stocks/search?query=apple&limit=10` | Search stock symbols and companies | No |
| GET | `/stocks/{ticker}/history?period=1mo&interval=1d` | Get historical OHLCV chart data | No |

Supported history periods:

```text
5d, 1mo, 3mo, 6mo, 1y, 2y, 5y
```

Supported intervals:

```text
1d, 1wk, 1mo
```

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
- PostgreSQL
- pgAdmin or another PostgreSQL client

### 1. Clone the repository

```bash
git clone <your-repository-url>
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

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Create PostgreSQL databases

Create two databases:

```text
paper_trading
paper_trading_test
```

The test database must be separate. The test suite creates and removes test tables and data.

### 5. Configure environment variables

Copy `.env.example` to `.env`, then provide your local values.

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

### 7. Start the API

```bash
python -m uvicorn main:app --reload
```

Open interactive Swagger documentation:

```text
http://127.0.0.1:8000/docs
```

## Running Tests

Run the automated test suite with:

```bash
python -m pytest -q
```

Tests use:

```text
paper_trading_test
```

`tests/conftest.py` verifies that `TEST_DATABASE_URL` targets a test database before recreating tables, so tests do not use or modify the development database.

Market prices are mocked during tests, so the test suite does not depend on Yahoo Finance or live prices.

## Running with Docker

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

Open Swagger:

```text
http://127.0.0.1:8000/docs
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

## Security Notes

- Passwords are hashed with bcrypt before storage.
- JWT secrets are loaded from environment variables.
- `.env` is excluded from Git.
- Private endpoints derive the user from the JWT.
- Clients cannot choose another user's `user_id`.
- CORS allowed origins are explicitly configured via `CORS_ORIGINS`.
- Unhandled server errors return generic JSON responses without exposing stack traces.
- PostgreSQL constraints provide defense in depth for balances, holdings, trades, and watchlists.
- Row-level locks help prevent concurrent overspending or overselling.

## Current Status

The backend API is complete and tested with an automated pytest suite, Docker Compose local setup, and GitHub Actions CI.

Planned next steps:

- React frontend dashboard
- Portfolio and stock price charts using `/stocks/{ticker}/history`
- Production deployment configuration