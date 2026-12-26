import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.database.connection import (
    connect_to_database,
    close_database_connection,
    get_database,
)


@pytest.fixture(scope="session", autouse=True)
def test_database():
    connect_to_database(test_mode=True)
    database = get_database()

    assert database.name == "roadresq_test", (
        "Safety check failed: tests must use roadresq_test."
    )

    yield database

    close_database_connection()


@pytest.fixture
def client(test_database):
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def dispatcher_headers():
    from app.core.config import DISPATCHER_API_KEY

    return {"X-API-Key": DISPATCHER_API_KEY}
