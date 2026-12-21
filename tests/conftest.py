import os
from decimal import Decimal
from urllib.parse import urlparse

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import main
from database import Base, get_db
from routers import market_data, trades
from services import pnl


TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")

if not TEST_DATABASE_URL:
    raise RuntimeError("TEST_DATABASE_URL is not configured")


test_db_name = urlparse(TEST_DATABASE_URL).path.lstrip("/")
if "test" not in test_db_name.lower():
    raise RuntimeError(
        f"Refusing to run destructive tests against non-test database: {test_db_name!r}"
    )

test_engine = create_engine(
    TEST_DATABASE_URL,
    pool_pre_ping=True,
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine,
)


def clear_database() -> None:
    with test_engine.begin() as connection:
        for table in reversed(Base.metadata.sorted_tables):
            connection.execute(table.delete())


@pytest.fixture(scope="session", autouse=True)
def create_test_schema():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    yield

    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


@pytest.fixture(autouse=True)
def clean_database():
    clear_database()

    yield

    clear_database()


@pytest.fixture
def client():
    def override_get_db():
        db = TestingSessionLocal()

        try:
            yield db
        finally:
            db.close()

    main.app.dependency_overrides[get_db] = override_get_db

    with TestClient(main.app) as test_client:
        yield test_client

    main.app.dependency_overrides.clear()


@pytest.fixture
def db_session():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(autouse=True)
def mock_prices(monkeypatch):
    prices = {
        "AAPL": Decimal("100.0000"),
        "TSLA": Decimal("200.0000"),
    }

    def fake_get_latest_price(ticker: str) -> Decimal:
        if ticker not in prices:
            raise HTTPException(
                status_code=404,
                detail="Stock ticker not found",
            )

        return prices[ticker]

    monkeypatch.setattr(
        trades,
        "get_latest_price",
        fake_get_latest_price,
    )

    monkeypatch.setattr(
        market_data,
        "get_latest_price",
        fake_get_latest_price,
    )

    monkeypatch.setattr(
        pnl,
        "get_latest_price",
        fake_get_latest_price,
    )

    return prices


@pytest.fixture
def register_user(client):
    def _register(
        username: str = "alice",
        password: str = "secure-password-123",
    ):
        response = client.post(
            "/signup",
            json={
                "username": username,
                "password": password,
            },
        )

        assert response.status_code == 200
        return response.json()

    return _register


@pytest.fixture
def login_user(client):
    def _login(
        username: str = "alice",
        password: str = "secure-password-123",
    ):
        response = client.post(
            "/login",
            data={
                "username": username,
                "password": password,
            },
        )

        assert response.status_code == 200

        token = response.json()["access_token"]

        return {
            "Authorization": f"Bearer {token}",
        }

    return _login


@pytest.fixture
def authenticated_headers(register_user, login_user):
    register_user()

    return login_user()