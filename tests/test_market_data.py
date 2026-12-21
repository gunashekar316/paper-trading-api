from datetime import datetime, timezone
from decimal import Decimal
from fastapi import HTTPException

from routers import market_data as market_data_router


def test_stock_search_returns_clean_results(
    client,
    monkeypatch,
):
    def fake_search_stocks(query: str, limit: int):
        assert query == "apple"
        assert limit == 5

        return [
            {
                "ticker": "AAPL",
                "name": "Apple Inc.",
                "exchange": "NMS",
                "quote_type": "EQUITY",
            }
        ]

    monkeypatch.setattr(
        market_data_router,
        "search_stocks",
        fake_search_stocks,
    )

    response = client.get(
        "/stocks/search",
        params={
            "query": " apple ",
            "limit": 5,
        },
    )

    assert response.status_code == 200

    assert response.json() == [
        {
            "ticker": "AAPL",
            "name": "Apple Inc.",
            "exchange": "NMS",
            "quote_type": "EQUITY",
        }
    ]


def test_stock_search_validates_query_and_limit(client):
    empty_query_response = client.get(
        "/stocks/search",
        params={"query": ""},
    )

    assert empty_query_response.status_code == 422

    invalid_limit_response = client.get(
        "/stocks/search",
        params={
            "query": "apple",
            "limit": 21,
        },
    )

    assert invalid_limit_response.status_code == 422


def test_stock_search_returns_provider_error(
    client,
    monkeypatch,
):
    def fake_search_stocks(query: str, limit: int):
        raise HTTPException(
            status_code=503,
            detail="Stock search is currently unavailable",
        )

    monkeypatch.setattr(
        market_data_router,
        "search_stocks",
        fake_search_stocks,
    )

    response = client.get(
        "/stocks/search",
        params={"query": "apple"},
    )

    assert response.status_code == 503
    assert (
        response.json()["detail"]
        == "Stock search is currently unavailable"
    )


def test_current_price_response_contract(client):
    response = client.get("/price/aapl")

    assert response.status_code == 200

    body = response.json()

    assert body == {
        "ticker": "AAPL",
        "current_price": "100.0000",
    }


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