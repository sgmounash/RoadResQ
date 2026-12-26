from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.security import require_dispatcher_api_key
from app.schemas.communication import (
    CommunicationCreate,
    CommunicationUpdate,
    CallSummaryCreate,
)
from app.services.communication_service import (
    create_communication,
    list_communications,
    update_communication,
    add_call_summary,
)

router = APIRouter(
    prefix="/api/communications",
    tags=["Communications"],
)


def communication_response(document: dict) -> dict:
    return {
        "communication_id": document["communication_id"],
        "incident_id": document["incident_id"],
        "hospital_id": document["hospital_id"],
        "delivery_mode": "simulated",
        "notification_status": document["notification_status"],
        "notification_time": document.get("notification_time"),
        "acknowledgement_time": document.get("acknowledgement_time"),
        "phone_call_required": document["phone_call_required"],
        "call_status": document.get("call_status"),
        "call_summary": document.get("call_summary"),
        "call_attempts": document.get("call_attempts", 0),
        "readiness_status": document["readiness_status"],
        "readiness_updated_at": document.get("readiness_updated_at"),
        "is_simulated": True,
        "notice": (
            "SIMULATED NOTIFICATION. RoadResQ sent no message. "
            "Statuses and call records are prototype entries and do not "
            "show that any hospital was contacted or replied."
        ),
    }


@router.get("")
def get_communications(
    incident_id: str | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    _: None = Depends(require_dispatcher_api_key),
):
    documents = list_communications(incident_id, skip, limit)

    return {
        "success": True,
        "data": [communication_response(doc) for doc in documents],
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def post_communication(
    payload: CommunicationCreate,
    _: None = Depends(require_dispatcher_api_key),
):
    try:
        document = create_communication(payload)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return {
        "success": True,
        "message": "Simulated communication record created. No message was sent.",
        "data": communication_response(document),
    }


@router.patch("/{communication_id}")
def patch_communication(
    communication_id: str,
    payload: CommunicationUpdate,
    _: None = Depends(require_dispatcher_api_key),
):
    try:
        document = update_communication(communication_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if document is None:
        raise HTTPException(status_code=404, detail="Communication not found.")

    return {
        "success": True,
        "data": communication_response(document),
    }


@router.post("/{communication_id}/call-summary")
def post_call_summary(
    communication_id: str,
    payload: CallSummaryCreate,
    _: None = Depends(require_dispatcher_api_key),
):
    try:
        document = add_call_summary(communication_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    if document is None:
        raise HTTPException(status_code=404, detail="Communication not found.")

    return {
        "success": True,
        "message": "Dispatcher-entered call record saved. This does not verify that a call occurred.",
        "data": communication_response(document),
    }
