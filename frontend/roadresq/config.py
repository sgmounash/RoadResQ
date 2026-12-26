from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

FRONTEND_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(FRONTEND_ROOT / ".env", override=False)


def _secret(name: str) -> str:
    value = os.getenv(name, "").strip()
    if value:
        return value

    try:
        import streamlit as st

        return str(st.secrets.get(name, "")).strip()
    except Exception:
        return ""


API_BASE_URL = _secret("ROADRESQ_API_BASE_URL") or "http://127.0.0.1:8001"
DISPATCHER_API_KEY = _secret("ROADRESQ_DISPATCHER_API_KEY")
REQUEST_TIMEOUT_SECONDS = 8


def parse_bool(value: str | bool | None, default: bool = False) -> bool:
    if isinstance(value, bool):
        return value
    if value is None or not str(value).strip():
        return default
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


DEMO_MODE = parse_bool(_secret("ROADRESQ_DEMO_MODE"))
