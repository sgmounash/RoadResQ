from uuid import uuid4

from app.database.connection import get_database
from app.schemas.ambulance import AmbulanceCreate
from app.services.ambulance_service import (
    create_ambulance,
    assign_ambulance,
    update_ambulance_status,
)


def make_incident():
    incident_id = f"INC-TEST-{uuid4().hex[:10].upper()}"
    get_database().incidents.insert_one({
        "incident_id": incident_id,
        "reporter_submission": {"victims_count": 2},
    })
    return incident_id


def test_create_ambulance_is_simulated():
    ambulance = create_ambulance(
        AmbulanceCreate(ambulance_type="Test ambulance")
    )
    assert ambulance["ambulance_id"].startswith("AMB-")
    assert ambulance["is_simulated"] is True
    assert ambulance["data_type"] == "simulated"


def test_assign_available_ambulance():
    incident_id = make_incident()
    ambulance = create_ambulance(
        AmbulanceCreate(ambulance_type="Test ambulance")
    )

    result = assign_ambulance(ambulance["ambulance_id"], incident_id)

    assert result is not None
    assert result["availability_status"] == "Assigned"
    assert result["assigned_incident_id"] == incident_id


def test_cannot_assign_ambulance_twice():
    incident_id = make_incident()
    ambulance = create_ambulance(
        AmbulanceCreate(ambulance_type="Test ambulance")
    )
    assign_ambulance(ambulance["ambulance_id"], incident_id)

    another_incident_id = make_incident()
    result = assign_ambulance(
        ambulance["ambulance_id"], another_incident_id
    )

    assert result is None


def test_cannot_assign_to_unknown_incident():
    ambulance = create_ambulance(
        AmbulanceCreate(ambulance_type="Test ambulance")
    )

    try:
        assign_ambulance(
            ambulance["ambulance_id"], "INC-DOES-NOT-EXIST"
        )
        assert False, "Expected ValueError for missing incident"
    except ValueError:
        pass


def test_assigned_ambulance_cannot_be_released_directly():
    incident_id = make_incident()
    ambulance = create_ambulance(
        AmbulanceCreate(ambulance_type="Test ambulance")
    )
    assign_ambulance(ambulance["ambulance_id"], incident_id)

    result = update_ambulance_status(
        ambulance["ambulance_id"], "Available"
    )

    assert result is None
    saved = get_database().ambulances.find_one(
        {"ambulance_id": ambulance["ambulance_id"]}
    )
    assert saved["availability_status"] == "Assigned"
