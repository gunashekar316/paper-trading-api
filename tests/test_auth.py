# password hash never leaks
# duplicate users are blocked
# correct credentials return JWT
# incorrect credentials fail
# protected routes reject missing JWT

import models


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


def test_deactivated_user_cannot_login_or_access_protected_routes(
    client,
    register_user,
    login_user,
    db_session,
):
    register_user()
    headers = login_user()

    user = (
        db_session.query(models.User)
        .filter(models.User.username == "alice")
        .first()
    )
    user.is_active = False
    db_session.commit()

    login_response = client.post(
        "/login",
        data={
            "username": "alice",
            "password": "secure-password-123",
        },
    )
    assert login_response.status_code == 403
    assert login_response.json()["detail"] == "Account is deactivated"

    portfolio_response = client.get("/portfolio", headers=headers)
    assert portfolio_response.status_code == 403
    assert portfolio_response.json()["detail"] == "Account is deactivated"