from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.security import require_dispatcher_api_key
from app.schemas.incident import (
    IncidentCreate,
    IncidentDispatcherResponse,
    IncidentDispatcherUpdate,
)
from app.services.recommendation_service import recommend_hospitals

from app.services.incident_service import (
    create_incident,
    get_incident,
    list_incidents,
    update_incident,
)

router = APIRouter(prefix="/api/incidents", tags=["Incidents"])


def public_incident_response(document: dict) -> dict:
    report = document["reporter_submission"]

    return {
        "incident_id": document["incident_id"],
        "accident_type": report.get("accident_type", "Unknown"),
        "victims_count": report.get("victims_count"),
        "location": report.get("location"),
        "incident_status": document["incident_status"],
        "submitted_at": report.get("submitted_at"),
        "emergency_instruction": (
            "CALL 112 IMMEDIATELY. Do not wait for RoadResQ submission, "
            "dispatcher response, or follow-up. RoadResQ is a prototype "
            "and is not connected to emergency services."
        ),
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def submit_incident(payload: IncidentCreate):
    document = create_incident(payload)
    return {
        "success": True,
        "message": "Incident report received.",
        "data": public_incident_response(document),
    }


@router.get("")
def get_incident_list(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    _: None = Depends(require_dispatcher_api_key),
):
    documents = list_incidents(skip=skip, limit=limit)

    return {
        "success": True,
        "data": [
            {
                "incident_id": doc["incident_id"],
                "incident_status": doc["incident_status"],
                "submitted_at": doc["reporter_submission"].get("submitted_at"),
            }
            for doc in documents
        ],
    }


@router.get(
    "/{incident_id}",
    response_model=IncidentDispatcherResponse,
)
def get_incident_details(
    incident_id: str,
    _: None = Depends(require_dispatcher_api_key),
):
    document = get_incident(incident_id)

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Incident not found.",
        )

    report = document.get("reporter_submission", {})

    return {
        "incident_id": document["incident_id"],
        "incident_status": document["incident_status"],
        "reporter_contact": report.get("reporter_contact", {}),
        "dispatcher_follow_up": document.get("dispatcher_follow_up", {}),
        "data_type": document.get("data_type", "user_entered"),
        "source": document.get("source", "Unknown"),
        "verification": document.get("verification", {}),
        "assessment": document.get(
            "assessment",
            {"status": "not_configured", "history": []},
        ),
    }



@router.patch(
    "/{incident_id}",
    response_model=IncidentDispatcherResponse,
)
def patch_incident(
    incident_id: str,
    payload: IncidentDispatcherUpdate,
    _: None = Depends(require_dispatcher_api_key),
):
    changes = payload.model_dump(
        exclude_unset=True,
        exclude_none=True,
        mode="json",
    )

    if not changes:
        raise HTTPException(
            status_code=422,
            detail="Provide at least one field to update.",
        )

    document = update_incident(incident_id, changes)

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Incident not found.",
        )

    report = document.get("reporter_submission", {})

    return {
        "incident_id": document["incident_id"],
        "incident_status": document["incident_status"],
        "reporter_contact": report.get("reporter_contact", {}),
        "dispatcher_follow_up": document.get("dispatcher_follow_up", {}),
        "data_type": document.get("data_type", "user_entered"),
        "source": document.get("source", "Unknown"),
        "verification": document.get("verification", {}),
        "assessment": document.get(
            "assessment",
            {"status": "not_configured", "history": []},
        ),
    }



@router.get("/{incident_id}/recommendations")
def get_hospital_recommendations(
    incident_id: str,
    radius_km: float = Query(default=50, gt=0, le=500),
    limit: int = Query(default=20, ge=1, le=100),
    _: None = Depends(require_dispatcher_api_key),
):
    try:
        result = recommend_hospitals(
            incident_id=incident_id,
            radius_km=radius_km,
            limit=limit,
        )
        return {"success": True, "data": result}
    except ValueError as exc:
        message = str(exc)
        code = 404 if message == "Incident not found." else 422
        raise HTTPException(status_code=code, detail=message)
