from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from app.database.connection import get_database
from app.models.communication import (
    communication_document,
    SIMULATION_NOTICE,
)
from app.schemas.communication import (
    CommunicationCreate,
    CommunicationUpdate,
    CallSummaryCreate,
)


def create_communication(
    payload: CommunicationCreate,
) -> dict[str, Any]:
    db = get_database()

    if not db.incidents.find_one({"incident_id": payload.incident_id}):
        raise ValueError("Incident not found.")

    if not db.hospitals.find_one({"hospital_id": payload.hospital_id}):
        raise ValueError("Hospital not found.")

    communication_id = f"COM-{uuid4().hex[:10].upper()}"

    document = communication_document({
        "communication_id": communication_id,
        "incident_id": payload.incident_id,
        "hospital_id": payload.hospital_id,
    })

    db.communications.insert_one(document)
    return document


def get_communication(communication_id: str) -> dict[str, Any] | None:
    return get_database().communications.find_one({
        "communication_id": communication_id
    })


def list_communications(
    incident_id: str | None = None,
    skip: int = 0,
    limit: int = 20,
) -> list[dict[str, Any]]:
    query = {}
    if incident_id:
        query["incident_id"] = incident_id

    return list(
        get_database().communications.find(query)
        .sort("created_at", -1)
        .skip(skip)
        .limit(min(limit, 100))
    )


def update_communication(
    communication_id: str,
    payload: CommunicationUpdate,
) -> dict[str, Any] | None:
    db = get_database()
    changes = payload.model_dump(exclude_unset=True)

    if not changes:
        raise ValueError("At least one update field is required.")

    if changes.get("notification_status") == "Sent":
        raise ValueError(
            "A simulated notification cannot be marked as actually sent."
        )

    if changes.get("notification_status") == "Acknowledged":
        raise ValueError(
            "An acknowledgement must not be recorded without verified evidence."
        )

    if "notification_status" in changes:
        changes["notification_time"] = datetime.now(timezone.utc)

    if "readiness_status" in changes:
        changes["readiness_updated_at"] = datetime.now(timezone.utc)

    event = {
        "event": "Dispatcher updated communication record",
        "changes": changes.copy(),
        "created_at": datetime.now(timezone.utc),
    }

    return db.communications.find_one_and_update(
        {"communication_id": communication_id},
        {
            "$set": changes,
            "$push": {"status_history": event},
            "$currentDate": {"updated_at": True},
        },
        return_document=True,
    )


def add_call_summary(
    communication_id: str,
    payload: CallSummaryCreate,
) -> dict[str, Any] | None:
    db = get_database()
    existing = db.communications.find_one({
        "communication_id": communication_id
    })

    if existing is None:
        return None

    if existing.get("call_attempts", 0) >= 20:
        raise ValueError("Maximum of 20 call attempts reached.")

    now = datetime.now(timezone.utc)
    answered = payload.call_status == "Answered"

    call_record = {
        "call_status": payload.call_status,
        "call_summary": payload.call_summary,
        "recorded_at": now,
    }

    event = {
        "event": "Dispatcher recorded a simulated call summary",
        "call_status": payload.call_status,
        "created_at": now,
    }

    return db.communications.find_one_and_update(
        {
            "communication_id": communication_id,
            "call_attempts": {"$lt": 20},
        },
        {
            "$set": {
                "call_status": payload.call_status,
                "call_summary": payload.call_summary,
                "phone_call_required": not answered,
            },
            "$inc": {"call_attempts": 1},
            "$push": {
                "call_history": call_record,
                "status_history": event,
            },
            "$currentDate": {"updated_at": True},
        },
        return_document=True,
    )
