
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


# =====================================
# 1. INCIDENT CREATION
# =====================================

class IncidentCreate(BaseModel):
    incident_type: str = Field(min_length=2)
    description: str | None = None

    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


# =====================================
# 2. INCIDENT STATUS UPDATE
# =====================================

class IncidentStatusUpdate(BaseModel):
    status: Literal[
        "reported",
        "assessed",
        "dispatched",
        "on_scene",
        "handed_over"
    ]


# =====================================
# 3. INCIDENT RESPONSE
# =====================================

class IncidentResponse(BaseModel):
    id: int
    incident_type: str
    description: str | None
    latitude: float
    longitude: float
    severity: str
    status: str

    model_config = {"from_attributes": True}


# =====================================
# 4. AMBULANCE REGISTRATION
# =====================================

class AmbulanceCreate(BaseModel):
    vehicle_number: str = Field(min_length=2)
    driver_name: str | None = None

    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


# =====================================
# 5. AMBULANCE RESPONSE
# =====================================

class AmbulanceResponse(BaseModel):
    id: int
    vehicle_number: str
    driver_name: str | None

    latitude: float
    longitude: float

    status: str
    is_simulated: bool

    model_config = {"from_attributes": True}


# =====================================
# 6. AMBULANCE ASSIGNMENT INPUT
# =====================================

class AssignmentCreate(BaseModel):
    incident_id: int = Field(gt=0)
    ambulance_id: int = Field(gt=0)


# =====================================
# 7. AMBULANCE ASSIGNMENT RESPONSE
# =====================================

class AssignmentResponse(BaseModel):
    id: int
    incident_id: int
    ambulance_id: int
    status: str
    assigned_at: datetime | None

    model_config = {"from_attributes": True}


# =====================================
# 8. INCIDENT HISTORY RESPONSE
# =====================================

class IncidentHistoryResponse(BaseModel):
    id: int
    incident_id: int
    previous_status: str | None
    new_status: str
    changed_at: datetime | None = None
    remarks: str | None = None

    model_config = {"from_attributes": True}


# =====================================
# 9. HOSPITAL REGISTRATION INPUT
# =====================================

class HospitalCreate(BaseModel):
    hospital_name: str = Field(min_length=2)
    address: str = Field(min_length=3)

    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)

    contact_number: str | None = None

    trauma_care: bool = False
    emergency_care: bool = True
    has_icu: bool = False


# =====================================
# 10. HOSPITAL RESPONSE
# =====================================

class HospitalResponse(BaseModel):
    id: int
    hospital_name: str
    address: str

    latitude: float
    longitude: float

    contact_number: str | None

    trauma_care: bool
    emergency_care: bool
    has_icu: bool

    availability_status: str
    is_simulated: bool

    model_config = {"from_attributes": True}


# =====================================
# 11. HOSPITAL NOTIFICATION INPUT
# =====================================

class HospitalNotificationCreate(BaseModel):
    incident_id: int = Field(gt=0)
    hospital_id: int = Field(gt=0)
    message: str | None = None


# =====================================
# 12. HOSPITAL NOTIFICATION RESPONSE
# =====================================

class HospitalNotificationResponse(BaseModel):
    id: int
    incident_id: int
    hospital_id: int
    notification_status: str
    message: str | None
    created_at: datetime | None
    is_simulated: int

    model_config = {"from_attributes": True}
