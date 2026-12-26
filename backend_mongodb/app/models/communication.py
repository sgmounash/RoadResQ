from typing import Any
from app.models.common import base_document


SIMULATION_NOTICE = (
    "SIMULATED NOTIFICATION. RoadResQ sent no message. "
    "Statuses and call records are prototype entries and do not show "
    "that any hospital was contacted or replied."
)


def communication_document(data: dict[str, Any]) -> dict[str, Any]:
    communication_id = data["communication_id"]
    document = base_document(communication_id)

    document.update({
        "communication_id": communication_id,
        "incident_id": data["incident_id"],
        "hospital_id": data["hospital_id"],
        "delivery_mode": "simulated",
        "notification_status": "Pending",
        "notification_time": None,
        "acknowledgement_time": None,
        "phone_call_required": True,
        "call_status": None,
        "call_summary": None,
        "call_attempts": 0,
        "readiness_status": "Unknown",
        "readiness_updated_at": None,
        "status_history": [{
            "event": "Communication record created",
            "status": "Pending",
            "created_at": document["created_at"],
        }],
        "data_type": "simulated",
        "source": "RoadResQ prototype",
        "is_simulated": True,
    })

    return document
