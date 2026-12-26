from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from app.database.connection import get_database
from app.models.handover import handover_document
from app.schemas.handover import HandoverCreate, HandoverUpdate


def create_handover(payload: HandoverCreate) -> dict[str, Any]:
    db = get_database()

    incident = db.incidents.find_one({"incident_id": payload.incident_id})
    if incident is None:
        raise ValueError("Incident not found.")

    hospital = db.hospitals.find_one({"hospital_id": payload.hospital_id})
    if hospital is None:
        raise ValueError("Hospital not found.")

    report = incident.get("reporter_submission", {})
    reported_count = report.get("victims_count")

    if reported_count is None:
        raise ValueError(
            "Incident victim count is unknown. Dispatcher verification is required."
        )

    if payload.victims_count > reported_count:
        raise ValueError("Handover victim count exceeds the reported incident count.")

    for field_name in ("unconscious_victims", "visible_bleeding"):
        value = getattr(payload, field_name)
        if value is not None and value > payload.victims_count:
            raise ValueError(f"{field_name} cannot exceed handover victims_count.")

    now = datetime.now(timezone.utc)
    handover_id = f"HND-{uuid4().hex[:10].upper()}"

    document = handover_document({
        **payload.model_dump(),
        "handover_id": handover_id,
        "handover_time": now if payload.handover_status == "Completed" else None,
    })

    db.handovers.insert_one(document)
    return document


def get_handover(handover_id: str) -> dict[str, Any] | None:
    return get_database().handovers.find_one({"handover_id": handover_id})


def list_handovers(
    incident_id: str,
    skip: int = 0,
    limit: int = 20,
) -> list[dict[str, Any]]:
    return list(
        get_database().handovers.find({"incident_id": incident_id})
        .sort("created_at", -1)
        .skip(skip)
        .limit(min(limit, 100))
    )


def update_handover(
    handover_id: str,
    payload: HandoverUpdate,
) -> dict[str, Any] | None:
    db = get_database()
    changes = payload.model_dump(exclude_unset=True)

    if not changes:
        raise ValueError("At least one update field is required.")

    existing = db.handovers.find_one({"handover_id": handover_id})
    if existing is None:
        return None

    if existing["handover_status"] in ("Completed", "Cancelled"):
        raise ValueError("Completed or cancelled handovers cannot be changed.")

    incident = db.incidents.find_one({
        "incident_id": existing["incident_id"]
    })

    if incident is None:
        raise ValueError("Associated incident not found.")

    reported_count = incident.get("reporter_submission", {}).get("victims_count")

    if reported_count is None:
        raise ValueError(
            "Incident victim count is unknown. Dispatcher verification is required."
        )

    new_count = changes.get("victims_count", existing["victims_count"])

    if new_count > reported_count:
        raise ValueError(
            "Handover victim count exceeds the reported incident count."
        )

    for field_name in ("unconscious_victims", "visible_bleeding"):
        value = changes.get(field_name, existing.get(field_name))
        if value is not None and value > new_count:
            raise ValueError(f"{field_name} cannot exceed victims_count.")

    if "handover_status" in changes:
        if changes["handover_status"] == "Completed":
            changes["handover_time"] = datetime.now(timezone.utc)
        elif changes["handover_status"] == "Cancelled":
            changes["handover_time"] = None

    return db.handovers.find_one_and_update(
        {
            "handover_id": handover_id,
            "handover_status": "Pending",
        },
        {
            "$set": changes,
            "$currentDate": {"updated_at": True},
        },
        return_document=True,
    )
