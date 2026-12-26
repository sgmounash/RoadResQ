from typing import Any
from app.models.common import base_document


def handover_document(data: dict[str, Any]) -> dict[str, Any]:
    handover_id = data["handover_id"]
    document = base_document(handover_id)

    document.update({
        "handover_id": handover_id,
        "incident_id": data["incident_id"],
        "hospital_id": data["hospital_id"],
        "victims_count": data["victims_count"],
        "unconscious_victims": data.get("unconscious_victims"),
        "visible_bleeding": data.get("visible_bleeding"),
        "handover_status": data.get("handover_status", "Pending"),
        "handover_time": data.get("handover_time"),
        "data_type": "simulated",
        "source": "RoadResQ prototype",
        "is_simulated": True,
    })

    return document
