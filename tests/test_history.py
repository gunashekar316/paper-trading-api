# newest trades first
# offset pagination works
# one user cannot read another user’s trades
# invalid pagination is rejected before database querying

def test_trade_history_is_paginated_and_private(
    client,
    authenticated_headers,
    register_user,
    login_user,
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

    sell_response = client.post(
        "/sell",
        headers=authenticated_headers,
        json={
            "ticker": "AAPL",
            "quantity": "1",
        },
    )

    assert sell_response.status_code == 201

    first_page_response = client.get(
        "/trades?offset=0&limit=1",
        headers=authenticated_headers,
    )

    assert first_page_response.status_code == 200

    first_page = first_page_response.json()

    assert first_page["total"] == 2
    assert first_page["offset"] == 0
    assert first_page["limit"] == 1
    assert len(first_page["items"]) == 1
    assert first_page["items"][0]["side"] == "SELL"

    second_page_response = client.get(
        "/trades?offset=1&limit=1",
        headers=authenticated_headers,
    )

    second_page = second_page_response.json()

    assert len(second_page["items"]) == 1
    assert second_page["items"][0]["side"] == "BUY"

    register_user(
        username="bob",
        password="another-secure-password",
    )

    bob_headers = login_user(
        username="bob",
        password="another-secure-password",
    )

    bob_history_response = client.get(
        "/trades",
        headers=bob_headers,
    )

    bob_history = bob_history_response.json()

    assert bob_history["total"] == 0
    assert bob_history["items"] == []


def test_trade_history_rejects_invalid_pagination(
    client,
    authenticated_headers,
):
    negative_offset = client.get(
        "/trades?offset=-1",
        headers=authenticated_headers,
    )

    assert negative_offset.status_code == 422

    too_large_limit = client.get(
        "/trades?limit=101",
        headers=authenticated_headers,
    )

    assert too_large_limit.status_code == 422