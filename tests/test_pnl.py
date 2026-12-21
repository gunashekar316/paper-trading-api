from decimal import Decimal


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