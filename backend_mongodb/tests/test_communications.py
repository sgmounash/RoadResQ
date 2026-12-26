from uuid import uuid4

from app.database.connection import get_database
from app.schemas.communication import (
    CommunicationCreate,
    CommunicationUpdate,
    CallSummaryCreate,
    CommunicationResponse,
)
from app.services.communication_service import (
    create_communication,
    update_communication,
    add_call_summary,
)


def make_incident_and_hospital():
    db = get_database()
    incident_id = f"INC-TEST-{uuid4().hex[:10].upper()}"
    hospital_id = f"HOS-TEST-{uuid4().hex[:10].upper()}"

    db.incidents.insert_one({
        "incident_id": incident_id,
        "reporter_submission": {"victims_count": 1},
    })
    db.hospitals.insert_one({
        "hospital_id": hospital_id,
        "hospital_name": "SIMULATED TEST HOSPITAL",
        "latitude": None,
        "longitude": None,
        "facility_type": None,
        "emergency_department": None,
        "trauma_care": None,
        "icu_available": None,
        "operating_hours": None,
        "capability_data_type": "simulated",
        "source_url": None,
        "verified_on": None,
        "capability_sources": [],
        "data_type": "simulated",
        "source": "Automated test only",
        "is_simulated": True,
    })

    return incident_id, hospital_id


def make_communication():
    incident_id, hospital_id = make_incident_and_hospital()
    return create_communication(
        CommunicationCreate(
            incident_id=incident_id,
            hospital_id=hospital_id,
        )
    )


def test_create_communication_is_simulated():
    communication = make_communication()

    assert communication["communication_id"].startswith("COM-")
    assert communication["delivery_mode"] == "simulated"
    assert communication["is_simulated"] is True

    response_model = CommunicationResponse.model_validate(communication)
    assert "SIMULATED NOTIFICATION" in response_model.notice


def test_cannot_mark_simulated_notification_as_sent():
    communication = make_communication()

    try:
        update_communication(
            communication["communication_id"],
            CommunicationUpdate(notification_status="Sent"),
        )
        assert False, "Expected ValueError"
    except ValueError:
        pass


def test_cannot_record_unverified_acknowledgement():
    communication = make_communication()

    try:
        update_communication(
            communication["communication_id"],
            CommunicationUpdate(notification_status="Acknowledged"),
        )
        assert False, "Expected ValueError"
    except ValueError:
        pass


def test_readiness_can_be_updated_independently():
    communication = make_communication()

    result = update_communication(
        communication["communication_id"],
        CommunicationUpdate(readiness_status="Confirmed"),
    )

    assert result is not None
    assert result["readiness_status"] == "Confirmed"


def test_call_summary_is_recorded_as_dispatcher_entry():
    communication = make_communication()

    result = add_call_summary(
        communication["communication_id"],
        CallSummaryCreate(
            call_status="Answered",
            call_summary="SIMULATED TEST ENTRY. No actual call was made.",
        ),
    )

    assert result is not None
    assert result["call_status"] == "Answered"
    assert result["call_attempts"] == 1
    assert result["phone_call_required"] is False
    assert "SIMULATED" in result["call_summary"]


def test_unanswered_call_keeps_follow_up_required():
    communication = make_communication()

    result = add_call_summary(
        communication["communication_id"],
        CallSummaryCreate(
            call_status="No answer",
            call_summary="SIMULATED TEST ENTRY. No actual call was made.",
        ),
    )

    assert result["phone_call_required"] is True
    assert result["call_attempts"] == 1
