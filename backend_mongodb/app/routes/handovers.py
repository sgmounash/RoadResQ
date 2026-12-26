from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.security import require_dispatcher_api_key
from app.schemas.handover import HandoverCreate, HandoverUpdate
from app.services.handover_service import (
    create_handover,
    list_handovers,
    update_handover,
)

router = APIRouter(prefix="/api/handovers", tags=["Handovers"])


def handover_response(document: dict) -> dict:
    return {
        "handover_id": document["handover_id"],
        "incident_id": document["incident_id"],
        "hospital_id": document["hospital_id"],
        "victims_count": document["victims_count"],
        "unconscious_victims": document.get("unconscious_victims"),
        "visible_bleeding": document.get("visible_bleeding"),
        "handover_status": document["handover_status"],
        "handover_time": document.get("handover_time"),
        "is_simulated": True,
        "notice": "PROTOTYPE RECORD. No hospital system received this handover.",
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def post_handover(
    payload: HandoverCreate,
    _: None = Depends(require_dispatcher_api_key),
):
    try:
        document = create_handover(payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return {
        "success": True,
        "message": "Prototype handover record created. No hospital was contacted.",
        "data": handover_response(document),
    }


@router.get("/{incident_id}")
def get_incident_handovers(
    incident_id: str,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    _: None = Depends(require_dispatcher_api_key),
):
    documents = list_handovers(incident_id, skip, limit)

    return {
        "success": True,
        "data": [handover_response(doc) for doc in documents],
    }


@router.patch("/{handover_id}")
def patch_handover(
    handover_id: str,
    payload: HandoverUpdate,
    _: None = Depends(require_dispatcher_api_key),
):
    try:
        document = update_handover(handover_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Handover not found or no longer pending.",
        )

    return {
        "success": True,
        "data": handover_response(document),
    }
