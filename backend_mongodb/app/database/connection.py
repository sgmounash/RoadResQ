from pymongo import MongoClient
from pymongo.database import Database

from app.core.config import (
    MONGODB_DB,
    MONGODB_URI,
    MONGODB_TEST_DB,
    MONGODB_TEST_URI,
    validate_test_database,
)

_client: MongoClient | None = None
_database: Database | None = None


def connect_to_database(test_mode: bool = False) -> None:
    global _client, _database

    if _client is not None:
        return

    if test_mode:
        validate_test_database()
        uri = MONGODB_TEST_URI
        database_name = MONGODB_TEST_DB
    else:
        uri = MONGODB_URI
        database_name = MONGODB_DB

    client = MongoClient(
        uri,
        serverSelectionTimeoutMS=5000,
        connectTimeoutMS=5000,
    )

    try:
        client.admin.command("ping")
    except Exception:
        client.close()
        raise

    _client = client
    _database = client[database_name]


def get_database() -> Database:
    if _database is None:
        raise RuntimeError("Database is not connected. Start the application first.")
    return _database


def close_database_connection() -> None:
    global _client, _database

    if _client is not None:
        _client.close()

    _client = None
    _database = None
