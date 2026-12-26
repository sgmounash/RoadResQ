from typing import Any
from uuid import uuid4

from pymongo import ReturnDocument

from app.database.connection import get_database
from app.models.ambulance import ambulance_document
from app.schemas.ambulance import AmbulanceCreate


def create_ambulance(payload: AmbulanceCreate) -> dict[str, Any]:
    db = get_database()
    data = payload.model_dump()

    ambulance_id = f"AMB-{uuid4().hex[:10].upper()}"

    document = ambulance_document({
        **data,
        "ambulance_id": ambulance_id,
        "data_type": "simulated",
        "source": "RoadResQ prototype demo data",
        "is_simulated": True,
    })

    db.ambulances.insert_one(document)
    return document


def get_ambulance(ambulance_id: str) -> dict[str, Any] | None:
    db = get_database()
    return db.ambulances.find_one({"ambulance_id": ambulance_id})


def list_ambulances(
    skip: int = 0,
    limit: int = 20,
) -> list[dict[str, Any]]:
    db = get_database()
    return list(
        db.ambulances.find({})
        .sort("ambulance_id", 1)
        .skip(skip)
        .limit(min(limit, 100))
    )


def assign_ambulance(
    ambulance_id: str,
    incident_id: str,
) -> dict[str, Any] | None:
    db = get_database()

    incident = db.incidents.find_one({"incident_id": incident_id})
    if incident is None:
        raise ValueError("Incident not found.")

    return db.ambulances.find_one_and_update(
        {
            "ambulance_id": ambulance_id,
            "availability_status": "Available",
            "assigned_incident_id": None,
        },
        {
            "$set": {
                "availability_status": "Assigned",
                "assigned_incident_id": incident_id,
            },
            "$currentDate": {"updated_at": True},
        },
        return_document=ReturnDocument.AFTER,
    )


def update_ambulance_status(
    ambulance_id: str,
    availability_status: str,
) -> dict[str, Any] | None:
    db = get_database()

    if availability_status not in ("Available", "Out of service"):
        raise ValueError("Only Available or Out of service can be set directly.")

    return db.ambulances.find_one_and_update(
        {
            "ambulance_id": ambulance_id,
            "availability_status": {"$ne": "Assigned"},
        },
        {
            "$set": {
                "availability_status": availability_status,
                "assigned_incident_id": None,
            },
            "$currentDate": {"updated_at": True},
        },
        return_document=ReturnDocument.AFTER,
    )
