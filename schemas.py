
from decimal import Decimal
from datetime import datetime

from pydantic import BaseModel, Field, ConfigDict, field_validator


# -------------------------
# USER SCHEMAS
# -------------------------

class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=8, max_length=128)

class UserResponse(BaseModel):
    id: int
    username: str
    cash_balance: Decimal

    model_config = ConfigDict(from_attributes=True)

class CurrentPriceResponse(BaseModel):
    ticker: str
    current_price: Decimal


# -------------------------
# TRADE SCHEMAS
# -------------------------

class TradeCreate(BaseModel):
    ticker: str = Field(min_length=1, max_length=20)
    quantity: Decimal = Field(
        gt=0,
        max_digits=18,
        decimal_places=6,
    )

    @field_validator("ticker")
    @classmethod
    def normalize_ticker(cls, value: str) -> str:
        ticker = value.strip().upper()

        if not ticker:
            raise ValueError("Ticker cannot be empty")

        return ticker

class TradeResponse(BaseModel):
    id: int
    ticker: str
    side: str
    quantity: Decimal
    price: Decimal
    total: Decimal
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class TradeHistoryResponse(BaseModel):
    items: list[TradeResponse]
    total: int
    offset: int
    limit: int


# -------------------------
# HOLDING SCHEMAS
# -------------------------

class HoldingResponse(BaseModel):
    ticker: str
    quantity: Decimal
    average_cost: Decimal

    model_config = ConfigDict(from_attributes=True)

class PortfolioResponse(BaseModel):
    username: str
    cash_balance: Decimal
    holdings: list[HoldingResponse]

class PositionPnLResponse(BaseModel):
    ticker: str
    quantity: Decimal
    average_cost: Decimal
    current_price: Decimal
    market_value: Decimal
    unrealized_pnl: Decimal

class PortfolioSummaryResponse(BaseModel):
    cash_balance: Decimal
    positions: list[PositionPnLResponse]
    total_market_value: Decimal
    total_unrealized_pnl: Decimal
    total_realized_pnl: Decimal
    net_liquidation_value: Decimal


# -------------------------
# WATCHLIST SCHEMAS
# -------------------------

class WatchlistCreate(BaseModel):
    ticker: str = Field(min_length=1, max_length=20)

    @field_validator("ticker")
    @classmethod
    def normalize_ticker(cls, value: str) -> str:
        ticker = value.strip().upper()

        if not ticker:
            raise ValueError("Ticker cannot be empty")

        return ticker

class WatchlistResponse(BaseModel):
    id: int
    ticker: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# -------------------------
# MARKETDATA SCHEMAS
# -------------------------

class StockSearchResult(BaseModel):
    ticker: str
    name: str
    exchange: str | None = None
    quote_type: str | None = None

class HistoricalPricePoint(BaseModel):
    timestamp: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: int

class HistoricalPriceResponse(BaseModel):
    ticker: str
    period: str
    interval: str
    points: list[HistoricalPricePoint]


# -------------------------
# AUTHENTICATION SCHEMAS
# -------------------------

class Token(BaseModel):
    access_token: str
    token_type: str


# -------------------------
# HEALTH SCHEMAS
# -------------------------

class HealthResponse(BaseModel):
    status: str
    database: str