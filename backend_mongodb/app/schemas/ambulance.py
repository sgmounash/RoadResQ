from typing import Literal
from pydantic import Field, model_validator
from app.schemas.common import APIModel

AmbulanceStatus = Literal["Available", "Assigned", "Out of service"]


class AmbulanceCreate(APIModel):
    ambulance_type: str
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    availability_status: AmbulanceStatus = "Available"
    assigned_incident_id: str | None = None

    @model_validator(mode="after")
    def validate_assignment(self):
        if self.availability_status == "Assigned" and not self.assigned_incident_id:
            raise ValueError("Assigned ambulance requires an incident ID.")
        if self.availability_status in ("Available", "Out of service") and self.assigned_incident_id:
            raise ValueError("Available or out-of-service ambulance cannot have an assigned incident.")
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Latitude and longitude must be supplied together.")
        return self


class AmbulanceResponse(AmbulanceCreate):
    ambulance_id: str
    data_type: str
    source: str
    is_simulated: bool
