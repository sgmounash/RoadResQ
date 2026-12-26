from math import radians, sin, cos, asin, sqrt
from typing import Any

from app.database.connection import get_database


def _distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate straight-line distance using Haversine."""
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


def recommend_hospitals(
    incident_id: str,
    radius_km: float = 50,
    limit: int = 20,
) -> dict[str, Any]:
    """Distance-ranked prototype; does not establish clinical suitability."""
    if not 0 < radius_km <= 500:
        raise ValueError("Radius must be greater than 0 and at most 500 km.")
    if not 1 <= limit <= 100:
        raise ValueError("Limit must be between 1 and 100.")

    db = get_database()
    incident = db.incidents.find_one({"incident_id": incident_id})

    if incident is None:
        raise ValueError("Incident not found.")

    report = incident.get("reporter_submission", {})
    location = report.get("location") or {}
    latitude = location.get("latitude")
    longitude = location.get("longitude")

    if latitude is None or longitude is None:
        return {
            "incident_id": incident_id,
            "recommendation_status": "location_missing",
            "message": "Verify incident location before ranking hospitals.",
            "distance_method": "Haversine straight-line distance",
            "results": [],
        }

    hospitals = db.hospitals.find({
        "latitude": {"$ne": None, "$exists": True},
        "longitude": {"$ne": None, "$exists": True},
    })

    results = []

    for hospital in hospitals:
        distance = _distance_km(
            latitude,
            longitude,
            hospital["latitude"],
            hospital["longitude"],
        )

        if distance > radius_km:
            continue

        capabilities = {
            "emergency_department": hospital.get("emergency_department"),
            "trauma_care": hospital.get("trauma_care"),
            "icu_available": hospital.get("icu_available"),
        }

        results.append({
            "hospital_id": hospital["hospital_id"],
            "hospital_name": hospital["hospital_name"],
            "distance_km": round(distance, 2),
            "distance_method": "Haversine straight-line; not road distance",
            "capabilities": capabilities,
            "unknown_capabilities": [
                key for key, value in capabilities.items() if value is None
            ],
            "availability": "Unknown",
            "readiness": "Unknown",
            "data_type": hospital.get("data_type", "Unknown"),
            "capability_data_type": hospital.get(
                "capability_data_type", "Unknown"
            ),
            "ranking_explanation": (
                "Ordered by straight-line distance only. Clinical suitability "
                "and hospital availability are not verified."
            ),
            "dispatcher_confirmation_required": True,
        })

    results.sort(key=lambda item: item["distance_km"])

    return {
        "incident_id": incident_id,
        "recommendation_status": "prototype_distance_ranking",
        "message": (
            "Distance-ranked hospitals only. Verify capabilities and availability "
            "with the hospital."
        ),
        "distance_method": "Haversine straight-line distance; no road routing",
        "results": results[:limit],
    }
