from fastapi import APIRouter, HTTPException, Query

from app.services.hospital_service import (
    get_hospital,
    list_hospitals,
    nearby_hospitals,
)

router = APIRouter(prefix="/api/hospitals", tags=["Hospitals"])


def hospital_response(document: dict, include_distance: bool = False) -> dict:
    result = {
        "hospital_id": document["hospital_id"],
        "hospital_name": document["hospital_name"],
        "latitude": document.get("latitude"),
        "longitude": document.get("longitude"),
        "facility_type": document.get("facility_type"),
        "emergency_department": document.get("emergency_department"),
        "trauma_care": document.get("trauma_care"),
        "icu_available": document.get("icu_available"),
        "operating_hours": document.get("operating_hours"),
        "capability_data_type": document.get("capability_data_type"),
        "source_url": document.get("source_url"),
        "verified_on": document.get("verified_on"),
        "capability_sources": document.get("capability_sources"),
        "data_type": document.get("data_type"),
        "source": document.get("source"),
        "is_simulated": document.get("is_simulated", False),
    }

    if include_distance:
        result["distance_km"] = document.get("distance_km")

    return result


@router.get("")
def get_hospitals(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
):
    documents = list_hospitals(skip=skip, limit=limit)

    return {
        "success": True,
        "data": [hospital_response(doc) for doc in documents],
    }


@router.get("/nearby")
def get_nearby_hospitals(
    latitude: float = Query(ge=-90, le=90),
    longitude: float = Query(ge=-180, le=180),
    radius_km: float = Query(default=25, gt=0, le=500),
    limit: int = Query(default=20, ge=1, le=100),
):
    documents = nearby_hospitals(
        latitude, longitude, radius_km, limit
    )

    return {
        "success": True,
        "distance_type": "straight_line_km",
        "data": [
            hospital_response(doc, include_distance=True)
            for doc in documents
        ],
    }


@router.get("/{hospital_id}")
def get_hospital_details(hospital_id: str):
    document = get_hospital(hospital_id)

    if document is None:
        raise HTTPException(status_code=404, detail="Hospital not found.")

    return {
        "success": True,
        "data": hospital_response(document),
    }
