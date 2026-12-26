from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

class CommunicationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    incident_id: str
    hospital_id: str


class CommunicationUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    notification_status: Literal["Pending", "Sent", "Acknowledged", "Failed"] | None = None
    phone_call_required: bool | None = None
    readiness_status: Literal["Unknown", "Confirmed", "Not confirmed"] | None = None


class CallSummaryCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    call_status: Literal["Answered", "No answer", "Busy"]
    call_summary: str = Field(min_length=1, max_length=2000)


class CommunicationResponse(BaseModel):
    communication_id: str
    incident_id: str
    hospital_id: str
    delivery_mode: Literal["simulated"] = "simulated"
    notification_status: str
    phone_call_required: bool
    call_status: str | None = None
    readiness_status: str = "Unknown"
    is_simulated: bool = True
    notice: str = (
        "SIMULATED NOTIFICATION. RoadResQ sent no message. "
        "Statuses and call records are prototype entries and do not show "
        "that any hospital was contacted or replied."
    )
