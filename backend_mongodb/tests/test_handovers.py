from uuid import uuid4

from app.database.connection import get_database
from app.schemas.handover import (
    HandoverCreate,
    HandoverUpdate,
    HandoverResponse,
)
from app.services.handover_service import (
    create_handover,
    update_handover,
)


def make_incident_and_hospital(victims_count=2):
    db = get_database()
    incident_id = f"INC-TEST-{uuid4().hex[:10].upper()}"
    hospital_id = f"HOS-TEST-{uuid4().hex[:10].upper()}"

    db.incidents.insert_one({
        "incident_id": incident_id,
        "reporter_submission": {"victims_count": victims_count},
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


def make_handover():
    incident_id, hospital_id = make_incident_and_hospital()
    return create_handover(
        HandoverCreate(
            incident_id=incident_id,
            hospital_id=hospital_id,
            victims_count=1,
            unconscious_victims=0,
            visible_bleeding=0,
        )
    )


def test_create_handover_is_prototype_record():
    handover = make_handover()

    assert handover["handover_id"].startswith("HND-")
    assert handover["handover_status"] == "Pending"
    assert handover["is_simulated"] is True

    response_model = HandoverResponse.model_validate(handover)
    assert "PROTOTYPE RECORD" in response_model.notice


def test_handover_cannot_exceed_reported_victim_count():
    incident_id, hospital_id = make_incident_and_hospital(
        victims_count=1
    )

    try:
        create_handover(
            HandoverCreate(
                incident_id=incident_id,
                hospital_id=hospital_id,
                victims_count=2,
            )
        )
        assert False, "Expected ValueError"
    except ValueError:
        pass


def test_handover_requires_known_incident_victim_count():
    incident_id, hospital_id = make_incident_and_hospital(
        victims_count=None
    )

    try:
        create_handover(
            HandoverCreate(
                incident_id=incident_id,
                hospital_id=hospital_id,
                victims_count=1,
            )
        )
        assert False, "Expected ValueError"
    except ValueError:
        pass


def test_victim_observation_counts_cannot_exceed_handover_count():
    incident_id, hospital_id = make_incident_and_hospital()

    try:
        create_handover(
            HandoverCreate(
                incident_id=incident_id,
                hospital_id=hospital_id,
                victims_count=1,
                unconscious_victims=2,
            )
        )
        assert False, "Expected ValueError"
    except ValueError:
        pass


def test_pending_handover_can_be_completed():
    handover = make_handover()

    result = update_handover(
        handover["handover_id"],
        HandoverUpdate(handover_status="Completed"),
    )

    assert result is not None
    assert result["handover_status"] == "Completed"
    assert result["handover_time"] is not None


def test_completed_handover_cannot_be_changed():
    handover = make_handover()
    update_handover(
        handover["handover_id"],
        HandoverUpdate(handover_status="Completed"),
    )

    try:
        update_handover(
            handover["handover_id"],
            HandoverUpdate(handover_status="Pending"),
        )
        assert False, "Expected ValueError"
    except ValueError:
        pass

def test_handover_update_cannot_exceed_incident_victim_count():
    incident_id, hospital_id = make_incident_and_hospital(
        victims_count=2
    )

    handover = create_handover(
        HandoverCreate(
            incident_id=incident_id,
            hospital_id=hospital_id,
            victims_count=1,
        )
    )

    try:
        update_handover(
            handover["handover_id"],
            HandoverUpdate(victims_count=3),
        )
        assert False, "Expected ValueError"
    except ValueError:
        pass
