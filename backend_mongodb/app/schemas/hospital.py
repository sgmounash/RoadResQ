from pydantic import Field, model_validator
from app.schemas.common import APIModel


class HospitalCreate(APIModel):
    hospital_name: str = Field(min_length=2, max_length=150)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    facility_type: str | None = None
    emergency_department: bool | None = None
    trauma_care: bool | None = None
    icu_available: bool | None = None
    operating_hours: str | None = None
    capability_data_type: str | None = None
    source_url: str | None = None
    verified_on: str | None = None
    capability_sources: dict[str, str] | None = None

    @model_validator(mode="after")
    def validate_coordinates(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Latitude and longitude must be supplied together.")
        return self


class HospitalResponse(HospitalCreate):
    hospital_id: str
    data_type: str
    source: str
    is_simulated: bool
