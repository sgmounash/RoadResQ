from typing import Any

from app.models.common import base_document


def incident_document(data: dict[str, Any]) -> dict[str, Any]:
    """Build a server-controlled incident document."""
    incident_id = data["incident_id"]

    document = base_document(incident_id)
    document.update({
        "incident_id": incident_id,
        "reporter_submission": data["reporter_submission"],
        "dispatcher_follow_up": data.get("dispatcher_follow_up", {}),
        "verification": data.get("verification", {}),
        "incident_status": data.get("incident_status", "Reported"),
        "status_history": data.get("status_history", []),
        "assessment": data.get(
            "assessment",
            {"status": "not_configured", "history": []},
        ),
        "data_type": "user_entered",
        "source": "RoadResQ public incident report",
    })

    return document
