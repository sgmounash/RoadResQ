from __future__ import annotations

from typing import Any

from roadresq.api_client import RoadResQClient


def data(payload: dict[str, Any]) -> Any:
    return payload.get("data", payload)


def records(client: RoadResQClient, path: str, *, protected: bool = True, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    payload = client.get(path, protected=protected, params=params)
    result = data(payload)
    return result if isinstance(result, list) else []


def selected_id(rows: list[dict[str, Any]], field: str, label: str) -> str | None:
    options = [str(row.get(field, "")) for row in rows if row.get(field)]
    if not options:
        return None
    return label if label in options else options[0]


def option_label(row: dict[str, Any], key: str, extra: str | None = None) -> str:
    value = str(row.get(key, "Unknown"))
    if extra and row.get(extra):
        value += f" · {row[extra]}"
    return value


def optional_text(value: str) -> str | None:
    cleaned = value.strip()
    return cleaned or None


def coordinates(location: Any) -> tuple[float, float] | None:
    if not isinstance(location, dict):
        return None
    latitude, longitude = location.get("latitude"), location.get("longitude")
    if latitude is None or longitude is None:
        return None
    try:
        return float(latitude), float(longitude)
    except (TypeError, ValueError):
        return None


def incident_options(client: RoadResQClient) -> list[dict[str, Any]]:
    return records(client, "/api/incidents", params={"skip": 0, "limit": 100})


def hospital_options(client: RoadResQClient) -> list[dict[str, Any]]:
    return records(client, "/api/hospitals", protected=False, params={"skip": 0, "limit": 100})
