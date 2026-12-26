from datetime import date, time
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator


class APIModel(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        populate_by_name=True,
    )


class Location(APIModel):
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    landmark: str | None = None
    manual_correction: str | None = None
    location_status: Literal["provided", "missing", "uncertain", "verified"] = "provided"

    @model_validator(mode="after")
    def validate_coordinates(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Latitude and longitude must be supplied together.")
        return self


class ReporterContact(APIModel):
    phone_number: str = Field(min_length=5, max_length=25)
    name: str | None = Field(default=None, max_length=120)


class AccidentDateTime(APIModel):
    reported_date: date | None = None
    reported_time: time | None = None
    timezone: str = "Asia/Kolkata"


class AttachmentMetadata(APIModel):
    attachment_id: str | None = None
    file_name: str = Field(min_length=1, max_length=255)
    file_type: str = Field(min_length=1, max_length=100)
    file_size: int = Field(gt=0)
    storage_reference: str | None = None
    uploaded_at: str | None = None


class VictimReport(APIModel):
    victim_ref: str | None = None
    consciousness: Literal["Conscious", "Unconscious", "Unknown"] = "Unknown"
