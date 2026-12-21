from sqlalchemy.exc import SQLAlchemyError

import main
from database import get_db


def test_health_returns_ok(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "database": "ok",
    }


def test_health_returns_503_when_database_fails(client):
    class BrokenSession:
        def execute(self, _statement):
            raise SQLAlchemyError("Database connection failed")

    def override_broken_db():
        yield BrokenSession()

    main.app.dependency_overrides[get_db] = override_broken_db

    response = client.get("/health")

    assert response.status_code == 503
    assert response.json()["detail"] == "Database unavailable"