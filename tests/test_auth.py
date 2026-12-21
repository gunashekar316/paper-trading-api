# password hash never leaks
# duplicate users are blocked
# correct credentials return JWT
# incorrect credentials fail
# protected routes reject missing JWT

def test_signup_returns_safe_user_response(client):
    response = client.post(
        "/signup",
        json={
            "username": "alice",
            "password": "secure-password-123",
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["username"] == "alice"
    assert body["cash_balance"] == "100000.00"
    assert "password" not in body
    assert "hashed_password" not in body


def test_signup_rejects_duplicate_username(
    client,
    register_user,
):
    register_user()

    response = client.post(
        "/signup",
        json={
            "username": "alice",
            "password": "another-secure-password",
        },
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Username already registered"


def test_login_returns_access_token(
    register_user,
    login_user,
):
    register_user()

    headers = login_user()

    assert "Authorization" in headers
    assert headers["Authorization"].startswith("Bearer ")


def test_login_rejects_incorrect_password(
    client,
    register_user,
):
    register_user()

    response = client.post(
        "/login",
        data={
            "username": "alice",
            "password": "wrong-password",
        },
    )

    assert response.status_code == 401


def test_portfolio_requires_jwt(client):
    response = client.get("/portfolio")

    assert response.status_code == 401