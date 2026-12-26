from typing import Any
from app.models.common import base_document


def hospital_document(data: dict[str, Any]) -> dict[str, Any]:
    hospital_id = data["hospital_id"]
    document = base_document(hospital_id)

    allowed_fields = {
        "hospital_name", "latitude", "longitude", "facility_type",
        "emergency_department", "trauma_care", "icu_available",
        "operating_hours", "capability_data_type", "source_url",
        "verified_on", "capability_sources", "data_type", "source",
        "is_simulated",
    }

    for field in allowed_fields:
        if field in data:
            document[field] = data[field]

    document["hospital_id"] = hospital_id

    if document.get("latitude") is not None:
        document["location_geo"] = {
            "type": "Point",
            "coordinates": [
                document["longitude"],
                document["latitude"],
            ],
        }

    return document
