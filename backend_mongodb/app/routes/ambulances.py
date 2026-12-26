from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from typing import Literal

from app.core.security import require_dispatcher_api_key
from app.services.ambulance_service import (
    assign_ambulance,
    get_ambulance,
    list_ambulances,
    update_ambulance_status,
)

router = APIRouter(prefix="/api/ambulances", tags=["Ambulances"])


class AmbulanceUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    availability_status: Literal["Available", "Assigned", "Out of service"]
    assigned_incident_id: str | None = Field(default=None, min_length=1)


def ambulance_response(document: dict) -> dict:
    return {
        "ambulance_id": document["ambulance_id"],
        "ambulance_type": document.get("ambulance_type"),
        "latitude": document.get("latitude"),
        "longitude": document.get("longitude"),
        "availability_status": document["availability_status"],
        "assigned_incident_id": document.get("assigned_incident_id"),
        "data_type": document.get("data_type"),
        "source": document.get("source"),
        "is_simulated": document.get("is_simulated", True),
    }


@router.get("")
def get_ambulance_list(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    _: None = Depends(require_dispatcher_api_key),
):
    documents = list_ambulances(skip=skip, limit=limit)
    return {
        "success": True,
        "data": [ambulance_response(doc) for doc in documents],
    }


@router.patch("/{ambulance_id}")
def patch_ambulance(
    ambulance_id: str,
    payload: AmbulanceUpdateRequest,
    _: None = Depends(require_dispatcher_api_key),
):
    if payload.availability_status == "Assigned":
        if not payload.assigned_incident_id:
            raise HTTPException(
                status_code=422,
                detail="An incident ID is required for assignment.",
            )
        try:
            document = assign_ambulance(
                ambulance_id, payload.assigned_incident_id
            )
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

        if document is None:
            raise HTTPException(
                status_code=409,
                detail="Ambulance is unavailable or already assigned.",
            )
    else:
        if payload.assigned_incident_id is not None:
            raise HTTPException(
                status_code=422,
                detail="Available or out-of-service ambulance cannot have an incident ID.",
            )

        document = update_ambulance_status(
            ambulance_id, payload.availability_status
        )

        if document is None:
            existing = get_ambulance(ambulance_id)
            if existing is None:
                raise HTTPException(status_code=404, detail="Ambulance not found.")
            raise HTTPException(
                status_code=409,
                detail="Assigned ambulance cannot be released through this endpoint.",
            )

    return {
        "success": True,
        "data": ambulance_response(document),
    }
