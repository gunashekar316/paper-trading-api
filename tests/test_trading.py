import threading
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

import main

from decimal import Decimal

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
import models


def test_buy_creates_holding_and_trade(
    client,
    authenticated_headers,
):
    response = client.post(
        "/buy",
        headers=authenticated_headers,
        json={
            "ticker": "aapl",
            "quantity": "2",
        },
    )

    assert response.status_code == 201

    trade = response.json()

    assert trade["ticker"] == "AAPL"
    assert trade["side"] == "BUY"
    assert Decimal(trade["quantity"]) == Decimal("2")
    assert Decimal(trade["price"]) == Decimal("100.0000")
    assert Decimal(trade["total"]) == Decimal("200.00")

    portfolio_response = client.get(
        "/portfolio",
        headers=authenticated_headers,
    )

    assert portfolio_response.status_code == 200

    portfolio = portfolio_response.json()

    assert Decimal(portfolio["cash_balance"]) == Decimal("99800.00")
    assert len(portfolio["holdings"]) == 1

    holding = portfolio["holdings"][0]

    assert holding["ticker"] == "AAPL"
    assert Decimal(holding["quantity"]) == Decimal("2.000000")
    assert Decimal(holding["average_cost"]) == Decimal("100.0000")


def test_second_buy_updates_weighted_average_cost(
    client,
    authenticated_headers,
    mock_prices,
):
    first_buy = client.post(
        "/buy",
        headers=authenticated_headers,
        json={
            "ticker": "AAPL",
            "quantity": "2",
        },
    )

    assert first_buy.status_code == 201

    mock_prices["AAPL"] = Decimal("120.0000")

    second_buy = client.post(
        "/buy",
        headers=authenticated_headers,
        json={
            "ticker": "AAPL",
            "quantity": "3",
        },
    )

    assert second_buy.status_code == 201

    portfolio_response = client.get(
        "/portfolio",
        headers=authenticated_headers,
    )

    portfolio = portfolio_response.json()
    holding = portfolio["holdings"][0]

    assert Decimal(holding["quantity"]) == Decimal("5.000000")
    assert Decimal(holding["average_cost"]) == Decimal("112.0000")
    assert Decimal(portfolio["cash_balance"]) == Decimal("99440.00")


def test_buy_rejects_insufficient_cash_without_changes(
    client,
    authenticated_headers,
):
    response = client.post(
        "/buy",
        headers=authenticated_headers,
        json={
            "ticker": "AAPL",
            "quantity": "1001",
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Insufficient cash balance"

    portfolio_response = client.get(
        "/portfolio",
        headers=authenticated_headers,
    )

    portfolio = portfolio_response.json()

    assert Decimal(portfolio["cash_balance"]) == Decimal("100000.00")
    assert portfolio["holdings"] == []

    history_response = client.get(
        "/trades",
        headers=authenticated_headers,
    )

    assert history_response.json()["total"] == 0


def test_partial_and_full_sell(
    client,
    authenticated_headers,
    mock_prices,
):
    buy_response = client.post(
        "/buy",
        headers=authenticated_headers,
        json={
            "ticker": "AAPL",
            "quantity": "3",
        },
    )

    assert buy_response.status_code == 201

    mock_prices["AAPL"] = Decimal("120.0000")

    partial_sell = client.post(
        "/sell",
        headers=authenticated_headers,
        json={
            "ticker": "AAPL",
            "quantity": "1",
        },
    )

    assert partial_sell.status_code == 201

    portfolio_response = client.get(
        "/portfolio",
        headers=authenticated_headers,
    )

    portfolio = portfolio_response.json()
    holding = portfolio["holdings"][0]

    assert Decimal(portfolio["cash_balance"]) == Decimal("99820.00")
    assert Decimal(holding["quantity"]) == Decimal("2.000000")
    assert Decimal(holding["average_cost"]) == Decimal("100.0000")

    full_sell = client.post(
        "/sell",
        headers=authenticated_headers,
        json={
            "ticker": "AAPL",
            "quantity": "2",
        },
    )

    assert full_sell.status_code == 201

    final_portfolio_response = client.get(
        "/portfolio",
        headers=authenticated_headers,
    )

    final_portfolio = final_portfolio_response.json()

    assert Decimal(final_portfolio["cash_balance"]) == Decimal("100060.00")
    assert final_portfolio["holdings"] == []


def test_sell_rejects_insufficient_shares_without_changes(
    client,
    authenticated_headers,
):
    buy_response = client.post(
        "/buy",
        headers=authenticated_headers,
        json={
            "ticker": "AAPL",
            "quantity": "1",
        },
    )

    assert buy_response.status_code == 201

    sell_response = client.post(
        "/sell",
        headers=authenticated_headers,
        json={
            "ticker": "AAPL",
            "quantity": "2",
        },
    )

    assert sell_response.status_code == 400
    assert sell_response.json()["detail"] == "Insufficient shares"

    portfolio_response = client.get(
        "/portfolio",
        headers=authenticated_headers,
    )

    portfolio = portfolio_response.json()
    holding = portfolio["holdings"][0]

    assert Decimal(portfolio["cash_balance"]) == Decimal("99900.00")
    assert Decimal(holding["quantity"]) == Decimal("1.000000")


def test_portfolio_response_contract(
    client,
    authenticated_headers,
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

    response = client.get(
        "/portfolio",
        headers=authenticated_headers,
    )

    assert response.status_code == 200

    body = response.json()

    assert set(body.keys()) == {
        "username",
        "cash_balance",
        "holdings",
    }

    assert body["username"] == "alice"
    assert body["cash_balance"] == "99800.00"

    assert body["holdings"] == [
        {
            "ticker": "AAPL",
            "quantity": "2.000000",
            "average_cost": "100.0000",
        }
    ]


def test_buy_rejects_zero_cent_trade_without_changes(
    client,
    authenticated_headers,
):
    response = client.post(
        "/buy",
        headers=authenticated_headers,
        json={
            "ticker": "AAPL",
            "quantity": "0.00001",
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Trade total must be at least $0.01"

    portfolio_response = client.get(
        "/portfolio",
        headers=authenticated_headers,
    )
    portfolio = portfolio_response.json()

    assert Decimal(portfolio["cash_balance"]) == Decimal("100000.00")
    assert portfolio["holdings"] == []

    history_response = client.get(
        "/trades",
        headers=authenticated_headers,
    )
    assert history_response.json()["total"] == 0


def test_sell_rejects_zero_cent_trade_without_changes(
    client,
    authenticated_headers,
):
    buy_response = client.post(
        "/buy",
        headers=authenticated_headers,
        json={
            "ticker": "AAPL",
            "quantity": "1",
        },
    )
    assert buy_response.status_code == 201

    sell_response = client.post(
        "/sell",
        headers=authenticated_headers,
        json={
            "ticker": "AAPL",
            "quantity": "0.00001",
        },
    )

    assert sell_response.status_code == 400
    assert sell_response.json()["detail"] == "Trade total must be at least $0.01"

    portfolio_response = client.get(
        "/portfolio",
        headers=authenticated_headers,
    )
    portfolio = portfolio_response.json()
    holding = portfolio["holdings"][0]

    assert Decimal(portfolio["cash_balance"]) == Decimal("99900.00")
    assert Decimal(holding["quantity"]) == Decimal("1.000000")

    history_response = client.get(
        "/trades",
        headers=authenticated_headers,
    )
    assert history_response.json()["total"] == 1


def test_concurrent_buys_prevent_overspending(
    client,
    authenticated_headers,
):
    # Spend $99,000 (990 AAPL @ $100) so $1,000.00 cash remains
    setup_buy = client.post(
        "/buy",
        headers=authenticated_headers,
        json={"ticker": "AAPL", "quantity": "990"},
    )
    assert setup_buy.status_code == 201

    barrier = threading.Barrier(2)

    def attempt_buy():
        with TestClient(main.app) as thread_client:
            barrier.wait(timeout=5)
            return thread_client.post(
                "/buy",
                headers=authenticated_headers,
                json={"ticker": "AAPL", "quantity": "7"},
            )

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [executor.submit(attempt_buy) for _ in range(2)]
        responses = [future.result() for future in futures]

    statuses = sorted(response.status_code for response in responses)
    assert statuses == [201, 400]

    rejected = next(r for r in responses if r.status_code == 400)
    assert rejected.json()["detail"] == "Insufficient cash balance"

    portfolio = client.get("/portfolio", headers=authenticated_headers).json()
    assert Decimal(portfolio["cash_balance"]) == Decimal("300.00")
    assert Decimal(portfolio["holdings"][0]["quantity"]) == Decimal("997.000000")

    trades = client.get("/trades", headers=authenticated_headers).json()
    assert trades["total"] == 2


def test_concurrent_sells_prevent_overselling(
    client,
    authenticated_headers,
):
    # Buy 3 AAPL @ $100 ($99,700.00 cash remaining)
    setup_buy = client.post(
        "/buy",
        headers=authenticated_headers,
        json={"ticker": "AAPL", "quantity": "3"},
    )
    assert setup_buy.status_code == 201

    barrier = threading.Barrier(2)

    def attempt_sell():
        with TestClient(main.app) as thread_client:
            barrier.wait(timeout=5)
            return thread_client.post(
                "/sell",
                headers=authenticated_headers,
                json={"ticker": "AAPL", "quantity": "2"},
            )

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [executor.submit(attempt_sell) for _ in range(2)]
        responses = [future.result() for future in futures]

    statuses = sorted(response.status_code for response in responses)
    assert statuses == [201, 400]

    rejected = next(r for r in responses if r.status_code == 400)
    assert rejected.json()["detail"] == "Insufficient shares"

    portfolio = client.get("/portfolio", headers=authenticated_headers).json()
    assert Decimal(portfolio["cash_balance"]) == Decimal("99900.00")
    assert Decimal(portfolio["holdings"][0]["quantity"]) == Decimal("1.000000")

    trades = client.get("/trades", headers=authenticated_headers).json()
    assert trades["total"] == 2


def test_deleting_user_with_trades_is_blocked(
    client,
    authenticated_headers,
    db_session,
):
    buy_response = client.post(
        "/buy",
        headers=authenticated_headers,
        json={"ticker": "AAPL", "quantity": "1"},
    )
    assert buy_response.status_code == 201

    user = (
        db_session.query(models.User)
        .filter(models.User.username == "alice")
        .first()
    )

    # ORM delete must fail rather than cascade-deleting trades
    db_session.delete(user)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # Direct SQL delete must also be blocked by ON DELETE RESTRICT
    with pytest.raises(IntegrityError):
        db_session.execute(
            text("DELETE FROM users WHERE id = :user_id"),
            {"user_id": user.id},
        )
        db_session.commit()
    db_session.rollback()

    assert db_session.query(models.Trade).count() == 1