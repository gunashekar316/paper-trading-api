from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

import yfinance as yf
import logging
from fastapi import HTTPException


YFINANCE_CACHE_DIR = Path(__file__).resolve().parent.parent / ".yfinance-cache"
YFINANCE_CACHE_DIR.mkdir(exist_ok=True)

yf.set_tz_cache_location(str(YFINANCE_CACHE_DIR))

logger = logging.getLogger(__name__)

PRICE_PRECISION = Decimal("0.0001")
MONEY_PRECISION = Decimal("0.01")


def calculate_trade_total(price: Decimal, quantity: Decimal) -> Decimal:
    return (price * quantity).quantize(
        MONEY_PRECISION,
        rounding=ROUND_HALF_UP,
    )


def get_latest_price(ticker: str) -> Decimal:
    try:
        raw_price = yf.Ticker(ticker).fast_info["last_price"]
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Market price is currently unavailable",
        ) from exc

    if raw_price is None:
        raise HTTPException(
            status_code=404,
            detail="Stock ticker not found",
        )

    try:
        price = Decimal(str(raw_price))
    except (InvalidOperation, TypeError, ValueError):
        raise HTTPException(
            status_code=503,
            detail="Market price is currently unavailable",
        )

    if not price.is_finite() or price <= 0:
        raise HTTPException(
            status_code=404,
            detail="Stock ticker not found",
        )

    return price.quantize(
        PRICE_PRECISION,
        rounding=ROUND_HALF_UP,
    )


def search_stocks(
    query: str,
    limit: int,
) -> list[dict]:
    try:
        search = yf.Search(
            query,
            max_results=limit,
            news_count=0,
            lists_count=0,
            include_cb=False,
            include_nav_links=False,
            include_research=False,
            recommended=0,
            raise_errors=True,
        )

        quotes = search.quotes or []

    except Exception as exc:
        logger.exception(
            "Market search failed for query: %s",
            query,
        )

        raise HTTPException(
            status_code=503,
            detail="Stock search is currently unavailable",
        ) from exc

    results = []
    seen_tickers = set()

    for quote in quotes:
        ticker = quote.get("symbol")

        if not ticker:
            continue

        ticker = ticker.upper()

        if ticker in seen_tickers:
            continue

        seen_tickers.add(ticker)

        results.append(
            {
                "ticker": ticker,
                "name": (
                    quote.get("longname")
                    or quote.get("shortname")
                    or ticker
                ),
                "exchange": (
                    quote.get("exchange")
                    or quote.get("exchDisp")
                ),
                "quote_type": quote.get("quoteType"),
            }
        )

    return results


def _convert_historical_price(value: object) -> Decimal:
    price = Decimal(str(value))

    if not price.is_finite() or price <= 0:
        raise ValueError("Historical price is invalid")

    return price.quantize(
        PRICE_PRECISION,
        rounding=ROUND_HALF_UP,
    )


def get_historical_prices(
    ticker: str,
    period: str,
    interval: str,
) -> list[dict]:
    try:
        history = yf.Ticker(ticker).history(
            period=period,
            interval=interval,
            auto_adjust=False,
        )
    except Exception as exc:
        logger.exception(
            "Historical price lookup failed for ticker: %s",
            ticker,
        )

        raise HTTPException(
            status_code=503,
            detail="Historical market data is currently unavailable",
        ) from exc

    if history.empty:
        raise HTTPException(
            status_code=404,
            detail="No historical data found for ticker",
        )

    points = []

    try:
        for timestamp, row in history.sort_index().iterrows():
            if hasattr(timestamp, "to_pydatetime"):
                timestamp = timestamp.to_pydatetime()

            volume = int(row["Volume"])

            if volume < 0:
                raise ValueError("Historical volume is invalid")

            points.append(
                {
                    "timestamp": timestamp,
                    "open": _convert_historical_price(row["Open"]),
                    "high": _convert_historical_price(row["High"]),
                    "low": _convert_historical_price(row["Low"]),
                    "close": _convert_historical_price(row["Close"]),
                    "volume": volume,
                }
            )

    except (
        KeyError,
        InvalidOperation,
        TypeError,
        ValueError,
    ) as exc:
        logger.exception(
            "Historical data response was malformed for ticker: %s",
            ticker,
        )

        raise HTTPException(
            status_code=503,
            detail="Historical market data is currently unavailable",
        ) from exc

    return points


def test_historical_prices_returns_chart_data(
    client,
    monkeypatch,
):
    def fake_get_historical_prices(
        ticker: str,
        period: str,
        interval: str,
    ):
        assert ticker == "AAPL"
        assert period == "1mo"
        assert interval == "1d"

        return [
            {
                "timestamp": datetime(
                    2026,
                    12,
                    1,
                    tzinfo=timezone.utc,
                ),
                "open": Decimal("100.0000"),
                "high": Decimal("105.0000"),
                "low": Decimal("99.0000"),
                "close": Decimal("102.0000"),
                "volume": 1000000,
            }
        ]

    monkeypatch.setattr(
        market_data_router,
        "get_historical_prices",
        fake_get_historical_prices,
    )

    response = client.get(
        "/stocks/aapl/history",
        params={
            "period": "1mo",
            "interval": "1d",
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["ticker"] == "AAPL"
    assert body["period"] == "1mo"
    assert body["interval"] == "1d"
    assert len(body["points"]) == 1

    point = body["points"][0]

    assert point["open"] == "100.0000"
    assert point["high"] == "105.0000"
    assert point["low"] == "99.0000"
    assert point["close"] == "102.0000"
    assert point["volume"] == 1000000


def test_historical_prices_rejects_invalid_options(client):
    invalid_period_response = client.get(
        "/stocks/AAPL/history",
        params={
            "period": "10y",
            "interval": "1d",
        },
    )

    assert invalid_period_response.status_code == 422

    invalid_interval_response = client.get(
        "/stocks/AAPL/history",
        params={
            "period": "1mo",
            "interval": "1h",
        },
    )

    assert invalid_interval_response.status_code == 422


def test_historical_prices_returns_provider_error(
    client,
    monkeypatch,
):
    def fake_get_historical_prices(
        ticker: str,
        period: str,
        interval: str,
    ):
        raise HTTPException(
            status_code=503,
            detail="Historical market data is currently unavailable",
        )

    monkeypatch.setattr(
        market_data_router,
        "get_historical_prices",
        fake_get_historical_prices,
    )

    response = client.get(
        "/stocks/AAPL/history",
    )

    assert response.status_code == 503
    assert (
        response.json()["detail"]
        == "Historical market data is currently unavailable"
    )