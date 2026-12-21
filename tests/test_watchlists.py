# ticker normalization works
# duplicates are rejected
# watchlists are user-private
# one user cannot delete another user’s data
# delete returns 204 and removes the item

def test_add_and_list_watchlist_item(
    client,
    authenticated_headers,
):
    add_response = client.post(
        "/watchlists",
        headers=authenticated_headers,
        json={
            "ticker": " aapl ",
        },
    )

    assert add_response.status_code == 201

    added_item = add_response.json()

    assert added_item["ticker"] == "AAPL"
    assert "id" in added_item
    assert "created_at" in added_item

    list_response = client.get(
        "/watchlists",
        headers=authenticated_headers,
    )

    assert list_response.status_code == 200

    watchlist = list_response.json()

    assert len(watchlist) == 1
    assert watchlist[0]["ticker"] == "AAPL"


def test_watchlist_rejects_duplicate_ticker(
    client,
    authenticated_headers,
):
    first_response = client.post(
        "/watchlists",
        headers=authenticated_headers,
        json={
            "ticker": "AAPL",
        },
    )

    assert first_response.status_code == 201

    second_response = client.post(
        "/watchlists",
        headers=authenticated_headers,
        json={
            "ticker": "aapl",
        },
    )

    assert second_response.status_code == 409
    assert (
        second_response.json()["detail"]
        == "Ticker already exists in watchlist"
    )


def test_watchlists_are_private(
    client,
    authenticated_headers,
    register_user,
    login_user,
):
    alice_add_response = client.post(
        "/watchlists",
        headers=authenticated_headers,
        json={
            "ticker": "AAPL",
        },
    )

    assert alice_add_response.status_code == 201

    register_user(
        username="bob",
        password="another-secure-password",
    )

    bob_headers = login_user(
        username="bob",
        password="another-secure-password",
    )

    bob_list_response = client.get(
        "/watchlists",
        headers=bob_headers,
    )

    assert bob_list_response.status_code == 200
    assert bob_list_response.json() == []

    bob_delete_response = client.delete(
        "/watchlists/AAPL",
        headers=bob_headers,
    )

    assert bob_delete_response.status_code == 404

    alice_list_response = client.get(
        "/watchlists",
        headers=authenticated_headers,
    )

    assert len(alice_list_response.json()) == 1
    assert alice_list_response.json()[0]["ticker"] == "AAPL"


def test_delete_watchlist_item(
    client,
    authenticated_headers,
):
    add_response = client.post(
        "/watchlists",
        headers=authenticated_headers,
        json={
            "ticker": "TSLA",
        },
    )

    assert add_response.status_code == 201

    delete_response = client.delete(
        "/watchlists/tsla",
        headers=authenticated_headers,
    )

    assert delete_response.status_code == 204
    assert delete_response.content == b""

    list_response = client.get(
        "/watchlists",
        headers=authenticated_headers,
    )

    assert list_response.status_code == 200
    assert list_response.json() == []