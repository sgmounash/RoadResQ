import os
from pathlib import Path
from dotenv import load_dotenv

BACKEND_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(BACKEND_ROOT / ".env")


def required_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Required environment variable {name} is missing.")
    return value


MONGODB_URI = required_env("MONGODB_URI")
MONGODB_DB = os.getenv("MONGODB_DB", "roadresq").strip()
DISPATCHER_API_KEY = required_env("DISPATCHER_API_KEY")

if len(DISPATCHER_API_KEY) < 16:
    raise RuntimeError("DISPATCHER_API_KEY must contain at least 16 characters.")

CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "").split(",")
    if origin.strip()
]

MONGODB_TEST_URI = os.getenv("MONGODB_TEST_URI", "").strip()
MONGODB_TEST_DB = os.getenv("MONGODB_TEST_DB", "").strip()


def validate_test_database() -> None:
    if not MONGODB_TEST_URI or not MONGODB_TEST_DB:
        raise RuntimeError("Test MongoDB URI and database name are required.")
    if not MONGODB_TEST_DB.endswith("_test"):
        raise RuntimeError("Test database name must end with _test.")
    if MONGODB_TEST_DB == MONGODB_DB:
        raise RuntimeError("Test database must differ from development database.")
