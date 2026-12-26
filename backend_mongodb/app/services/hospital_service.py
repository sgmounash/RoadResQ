from math import asin, cos, radians, sin, sqrt
from typing import Any
from uuid import uuid4

from pymongo.errors import DuplicateKeyError

from app.database.connection import get_database
from app.models.hospital import hospital_document
from app.schemas.hospital import HospitalCreate


def create_hospital(payload: HospitalCreate) -> dict[str, Any]:
    """Internal registration for sourced or explicitly simulated records."""
    db = get_database()
    data = payload.model_dump()

    capability_source = data.get("capability_data_type")
    is_simulated = capability_source == "simulated"

    document = hospital_document({
        **data,
        "hospital_id": f"HOS-{uuid4().hex[:10].upper()}",
        "data_type": "simulated" if is_simulated else "documented",
        "source": data.get("source_url") or "Source not provided",
        "is_simulated": is_simulated,
    })

    db.hospitals.insert_one(document)
    return document


def get_hospital(hospital_id: str) -> dict[str, Any] | None:
    db = get_database()
    return db.hospitals.find_one({"hospital_id": hospital_id})


def list_hospitals(skip: int = 0, limit: int = 20) -> list[dict[str, Any]]:
    db = get_database()
    return list(
        db.hospitals.find({})
        .sort("hospital_name", 1)
        .skip(skip)
        .limit(min(limit, 100))
    )


def _distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate straight-line distance using the Haversine formula."""
    earth_radius_km = 6371.0

    d_lat = radians(lat2 - lat1)
    d_lon = radians(lon2 - lon1)

    value = (
        sin(d_lat / 2) ** 2
        + cos(radians(lat1))
        * cos(radians(lat2))
        * sin(d_lon / 2) ** 2
    )

    return 2 * earth_radius_km * asin(sqrt(min(1.0, value)))


def nearby_hospitals(
    latitude: float,
    longitude: float,
    radius_km: float = 25,
    limit: int = 20,
) -> list[dict[str, Any]]:
    if not -90 <= latitude <= 90:
        raise ValueError("Invalid latitude.")
    if not -180 <= longitude <= 180:
        raise ValueError("Invalid longitude.")
    if not 0 < radius_km <= 500:
        raise ValueError("Radius must be greater than 0 and at most 500 km.")

    db = get_database()
    results = []

    cursor = db.hospitals.find({
        "latitude": {"$ne": None, "$exists": True},
        "longitude": {"$ne": None, "$exists": True},
    })

    for hospital in cursor:
        distance = _distance_km(
            latitude,
            longitude,
            hospital["latitude"],
            hospital["longitude"],
        )

        if distance <= radius_km:
            hospital["distance_km"] = round(distance, 2)
            results.append(hospital)

    results.sort(key=lambda item: item["distance_km"])
    return results[:min(limit, 100)]
