from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class HandoverCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    incident_id: str
    hospital_id: str
    victims_count: int = Field(ge=1)
    unconscious_victims: int | None = Field(default=None, ge=0)
    visible_bleeding: int | None = Field(default=None, ge=0)
    handover_status: Literal["Pending", "Completed"] = "Pending"


class HandoverUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    victims_count: int | None = Field(default=None, ge=1)
    unconscious_victims: int | None = Field(default=None, ge=0)
    visible_bleeding: int | None = Field(default=None, ge=0)
    handover_status: Literal["Pending", "Completed", "Cancelled"] | None = None


class HandoverResponse(BaseModel):
    handover_id: str
    incident_id: str
    hospital_id: str
    victims_count: int
    unconscious_victims: int | None = None
    visible_bleeding: int | None = None
    handover_status: str
    handover_time: str | None = None
    is_simulated: bool = True
    notice: str = "PROTOTYPE RECORD. No hospital system received this handover."
