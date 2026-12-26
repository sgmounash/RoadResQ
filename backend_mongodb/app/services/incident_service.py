from datetime import datetime, timezone
from uuid import uuid4
from typing import Any

from pymongo.errors import DuplicateKeyError

from app.database.connection import get_database
from app.models.incident import incident_document
from app.schemas.incident import IncidentCreate


def create_incident(payload: IncidentCreate) -> dict[str, Any]:
    db = get_database()

    incident_id = f"INC-{uuid4().hex[:10].upper()}"
    now = datetime.now(timezone.utc)

    report = payload.model_dump(mode="json")

    reporter_submission = {
        **report,
        "submitted_at": now,
    }

    document = incident_document({
        "incident_id": incident_id,
        "reporter_submission": reporter_submission,
        "dispatcher_follow_up": {},
        "verification": {
            "required": not bool(report.get("location")),
            "flags": (
                ["Location verification required"]
                if not report.get("location")
                else []
            ),
        },
        "incident_status": "Reported",
        "status_history": [{
            "status": "Reported",
            "changed_at": now,
            "changed_by": "system",
        }],
        "assessment": {
            "status": "not_configured",
            "history": [],
        },
    })

    db.incidents.insert_one(document)
    return document


def get_incident(incident_id: str) -> dict[str, Any] | None:
    db = get_database()
    return db.incidents.find_one({"incident_id": incident_id})


def list_incidents(
    skip: int = 0,
    limit: int = 20,
) -> list[dict[str, Any]]:
    db = get_database()

    return list(
        db.incidents.find({})
        .sort("created_at", -1)
        .skip(skip)
        .limit(min(limit, 100))
    )


def update_incident(
    incident_id: str,
    payload: dict[str, Any],
) -> dict[str, Any] | None:
    from pymongo import ReturnDocument
    from datetime import datetime, timezone

    db = get_database()
    now = datetime.now(timezone.utc)

    updates: dict[str, Any] = {}
    history_updates: dict[str, Any] = {}

    follow_up = payload.get("dispatcher_follow_up")
    if follow_up:
        for field, value in follow_up.items():
            updates[f"dispatcher_follow_up.{field}"] = value

        history_updates["dispatcher_follow_up"] = {
            "updated_at": now,
            "updated_fields": list(follow_up.keys()),
        }

    verification = payload.get("verification")
    if verification:
        for field, value in verification.items():
            updates[f"verification.{field}"] = value

    new_status = payload.get("incident_status")
    if new_status:
        updates["incident_status"] = new_status

    updates["updated_at"] = now

    update_document: dict[str, Any] = {"$set": updates}

    if new_status:
        update_document["$push"] = {
            "status_history": {
                "status": new_status,
                "changed_at": now,
                "changed_by": "dispatcher",
            }
        }

    if history_updates:
        update_document.setdefault("$push", {}).update({
            "dispatcher_follow_up.history": history_updates[
                "dispatcher_follow_up"
            ]
        })

    return db.incidents.find_one_and_update(
        {"incident_id": incident_id},
        update_document,
        return_document=ReturnDocument.AFTER,
    )
