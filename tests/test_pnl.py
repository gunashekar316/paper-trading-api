from decimal import Decimal
from fastapi import HTTPException
from services import pnl as pnl_service

def test_portfolio_summary_calculates_realized_and_unrealized_pnl(
    client,
    authenticated_headers,
    mock_prices,
):
    buy_response = client.post(
        "/buy",
        headers=authenticated_headers,
        json={
            "ticker": "AAPL",
            "quantity": "2",
        },
    )

    assert buy_response.status_code == 201

    mock_prices["AAPL"] = Decimal("120.0000")

    sell_response = client.post(
        "/sell",
        headers=authenticated_headers,
        json={
            "ticker": "AAPL",
            "quantity": "1",
        },
    )

    assert sell_response.status_code == 201

    mock_prices["AAPL"] = Decimal("110.0000")

    summary_response = client.get(
        "/portfolio/summary",
        headers=authenticated_headers,
    )

    assert summary_response.status_code == 200

    summary = summary_response.json()

    assert Decimal(summary["cash_balance"]) == Decimal("99920.00")
    assert Decimal(summary["total_market_value"]) == Decimal("110.00")
    assert Decimal(summary["total_realized_pnl"]) == Decimal("20.00")
    assert Decimal(summary["total_unrealized_pnl"]) == Decimal("10.00")
    assert Decimal(summary["net_liquidation_value"]) == Decimal("100030.00")

    position = summary["positions"][0]

    assert position["ticker"] == "AAPL"
    assert Decimal(position["quantity"]) == Decimal("1.000000")
    assert Decimal(position["average_cost"]) == Decimal("100.0000")
    assert Decimal(position["current_price"]) == Decimal("110.0000")
    assert Decimal(position["market_value"]) == Decimal("110.00")
    assert Decimal(position["unrealized_pnl"]) == Decimal("10.00")


def test_pnl_multi_buy_full_liquidation_and_repurchase(
    client,
    authenticated_headers,
    mock_prices,
):
    # Buy 2 AAPL @ 100.0000 ($200.00) and 3 AAPL @ 120.0000 ($360.00) -> avg_cost 112.0000
    assert client.post("/buy", headers=authenticated_headers, json={"ticker": "AAPL", "quantity": "2"}).status_code == 201
    mock_prices["AAPL"] = Decimal("120.0000")
    assert client.post("/buy", headers=authenticated_headers, json={"ticker": "AAPL", "quantity": "3"}).status_code == 201

    # Partial sell 2 @ 130.0000 -> realized = (130 - 112) * 2 = +36.00
    mock_prices["AAPL"] = Decimal("130.0000")
    assert client.post("/sell", headers=authenticated_headers, json={"ticker": "AAPL", "quantity": "2"}).status_code == 201

    # Full liquidation: sell remaining 3 @ 102.0000 -> realized = (102 - 112) * 3 = -30.00 (cumulative +6.00)
    mock_prices["AAPL"] = Decimal("102.0000")
    assert client.post("/sell", headers=authenticated_headers, json={"ticker": "AAPL", "quantity": "3"}).status_code == 201

    # Summary while flat (no holdings) still preserves realized P&L
    flat_summary = client.get("/portfolio/summary", headers=authenticated_headers).json()
    assert flat_summary["positions"] == []
    assert Decimal(flat_summary["total_market_value"]) == Decimal("0.00")
    assert Decimal(flat_summary["total_unrealized_pnl"]) == Decimal("0.00")
    assert Decimal(flat_summary["total_realized_pnl"]) == Decimal("6.00")
    assert Decimal(flat_summary["net_liquidation_value"]) == Decimal("100006.00")

    # Repurchase 4 AAPL @ 150.0000 -> fresh average_cost = 150.0000 (old 112.0000 must not carry over)
    mock_prices["AAPL"] = Decimal("150.0000")
    assert client.post("/buy", headers=authenticated_headers, json={"ticker": "AAPL", "quantity": "4"}).status_code == 201

    mock_prices["AAPL"] = Decimal("160.0000")
    summary = client.get("/portfolio/summary", headers=authenticated_headers).json()

    assert Decimal(summary["cash_balance"]) == Decimal("99406.00")
    assert Decimal(summary["total_market_value"]) == Decimal("640.00")
    assert Decimal(summary["total_realized_pnl"]) == Decimal("6.00")
    assert Decimal(summary["total_unrealized_pnl"]) == Decimal("40.00")
    assert Decimal(summary["net_liquidation_value"]) == Decimal("100046.00")

    pos = summary["positions"][0]
    assert Decimal(pos["average_cost"]) == Decimal("150.0000")
    assert Decimal(pos["unrealized_pnl"]) == Decimal("40.00")


def test_pnl_decimal_rounding_consistency(
    client,
    authenticated_headers,
    mock_prices,
):
    assert client.post("/buy", headers=authenticated_headers, json={"ticker": "AAPL", "quantity": "1"}).status_code == 201
    mock_prices["AAPL"] = Decimal("101.0000")
    assert client.post("/buy", headers=authenticated_headers, json={"ticker": "AAPL", "quantity": "2"}).status_code == 201

    # avg_cost = (100 + 202) / 3 = 100.6667
    mock_prices["AAPL"] = Decimal("105.0000")
    assert client.post("/sell", headers=authenticated_headers, json={"ticker": "AAPL", "quantity": "1"}).status_code == 201

    # realized = (105.0000 - 100.6667) * 1 = 4.3333 -> 4.33
    # unrealized at 100.0000: market = 200.00, cost_basis = 2 * 100.6667 = 201.3334 -> 201.33, unrealized = -1.33
    mock_prices["AAPL"] = Decimal("100.0000")
    summary = client.get("/portfolio/summary", headers=authenticated_headers).json()

    assert Decimal(summary["total_realized_pnl"]) == Decimal("4.33")
    assert Decimal(summary["total_unrealized_pnl"]) == Decimal("-1.33")
    assert Decimal(summary["positions"][0]["average_cost"]) == Decimal("100.6667")


def test_portfolio_summary_returns_503_when_holding_price_unavailable(
    client,
    authenticated_headers,
    monkeypatch,
):
    assert client.post("/buy", headers=authenticated_headers, json={"ticker": "AAPL", "quantity": "1"}).status_code == 201

    def failing_price(_ticker: str):
        raise HTTPException(
            status_code=503,
            detail="Market price is currently unavailable",
        )

    monkeypatch.setattr(pnl_service, "get_latest_price", failing_price)

    response = client.get("/portfolio/summary", headers=authenticated_headers)
    assert response.status_code == 503
    assert response.json()["detail"] == "Market price is currently unavailable"