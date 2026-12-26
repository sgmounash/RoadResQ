from pydantic import Field, model_validator
from app.schemas.common import (
    APIModel,
    Location,
    ReporterContact,
    AccidentDateTime,
    AttachmentMetadata,
    VictimReport,
)

AccidentType = (
    "Two-wheeler collision",
    "Car collision",
    "Multi-vehicle collision",
    "Pedestrian accident",
    "Vehicle rollover",
    "Other",
    "Unknown",
)


class IncidentCreate(APIModel):
    location: Location | None = None
    accident_datetime: AccidentDateTime | None = None
    accident_type: str = "Unknown"
    other_accident_description: str | None = None
    victims_count: int | None = Field(default=None, ge=1)
    victims: list[VictimReport] = Field(default_factory=list)
    additional_information: str | None = None
    reporter_contact: ReporterContact
    attachments: list[AttachmentMetadata] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_report(self):
        if self.accident_type not in AccidentType:
            raise ValueError("Unsupported accident type.")
        if self.victims_count is None and self.victims:
            raise ValueError("Do not create individual victim records when total count is unknown.")
        if self.victims_count is not None and len(self.victims) > self.victims_count:
            raise ValueError("Victim entries cannot exceed the reported victim count.")
        if self.accident_type == "Other" and not self.other_accident_description:
            raise ValueError("Provide a short description when accident type is Other.")
        return self


class DispatcherFollowUp(APIModel):
    visible_bleeding: str = "Unknown"
    severe_bleeding: str = "Unknown"
    trapped_victims: str = "Unknown"
    fire_smoke: str = "Unknown"
    notes: str | None = None


class IncidentStatusUpdate(APIModel):
    incident_status: str


class IncidentPublicResponse(APIModel):
    incident_id: str
    incident_status: str
    submitted_at: str
    assessment_status: str = "not_configured"
    emergency_instruction: str = (
        "CALL 112 IMMEDIATELY. Do not wait for RoadResQ. "
        "RoadResQ is not connected to emergency services."
    )


class IncidentDispatcherResponse(APIModel):
    dispatcher_follow_up: dict = Field(default_factory=dict)
    incident_id: str
    incident_status: str
    reporter_contact: ReporterContact
    data_type: str
    source: str
    verification: dict
    assessment: dict
from typing import Literal

class DispatcherFollowUpUpdate(APIModel):
    visible_bleeding: Literal["Yes", "No", "Unknown"] | None = None
    severe_bleeding: Literal["Yes", "No", "Unknown"] | None = None
    trapped_victims: Literal["Yes", "No", "Unknown"] | None = None
    fire_smoke: Literal["Yes", "No", "Unknown"] | None = None
    notes: str | None = None


class VerificationUpdate(APIModel):
    required: bool | None = None
    flags: list[str] | None = None


class IncidentDispatcherUpdate(APIModel):
    dispatcher_follow_up: DispatcherFollowUpUpdate | None = None
    verification: VerificationUpdate | None = None
    incident_status: Literal[
        "Reported",
        "In progress",
        "Closed",
        "Cancelled",
    ] | None = None

