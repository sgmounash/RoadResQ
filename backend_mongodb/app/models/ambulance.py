from typing import Any
from app.models.common import base_document


def ambulance_document(data: dict[str, Any]) -> dict[str, Any]:
    ambulance_id = data["ambulance_id"]
    document = base_document(ambulance_id)

    allowed_fields = {
        "ambulance_id",
        "ambulance_type",
        "latitude",
        "longitude",
        "availability_status",
        "assigned_incident_id",
        "data_type",
        "source",
        "is_simulated",
    }

    for field in allowed_fields:
        if field in data:
            document[field] = data[field]

    document["ambulance_id"] = ambulance_id
    return document
