from __future__ import annotations

import pytest

from roadresq.api_client import APIError, RoadResQClient
from roadresq.config import parse_bool
from roadresq.demo_client import DemoModeClient, make_client
from roadresq.demo_data import DEMO_NOTICE


def test_demo_mode_bool_configuration():
    assert parse_bool("true") is True
    assert parse_bool("YES") is True
    assert parse_bool("1") is True
    assert parse_bool("false") is False
    assert parse_bool(None) is False


def test_demo_client_needs_no_key_or_backend_client():
    client = make_client(True, {})

    assert isinstance(client, DemoModeClient)
    assert client.dispatcher_configured is True
    assert client.is_demo_mode is True
    assert not isinstance(client, RoadResQClient)
    assert not hasattr(client, "session")


def test_demo_data_is_marked_sample_and_unknown_is_preserved():
    client = DemoModeClient({})
    hospitals = client.get("/api/hospitals", protected=False)["data"]

    assert hospitals
    assert all(row["data_type"] == "simulated" for row in hospitals)
    assert all("SAMPLE" in row["hospital_name"] for row in hospitals)
    assert any(row["icu_available"] is None for row in hospitals)
    assert "SAMPLE / SIMULATED" in DEMO_NOTICE


def test_demo_mode_updates_only_session_local_records():
    session_state = {}
    client = DemoModeClient(session_state)
    result = client.patch(
        "/api/ambulances/AMB-SIM-001",
        {"availability_status": "Out of service", "assigned_incident_id": None},
        protected=True,
    )

    assert result["data"]["availability_status"] == "Out of service"
    assert session_state["_roadresq_demo_records"]["ambulances"][0]["availability_status"] == "Out of service"
    assert DemoModeClient({}).get("/api/ambulances")["data"][0]["availability_status"] == "Available"


def test_unknown_victim_count_uses_backend_validation_message_in_demo():
    client = DemoModeClient({})

    with pytest.raises(APIError, match="Incident victim count is unknown. Dispatcher verification is required") as error:
        client.post(
            "/api/handovers",
            {
                "incident_id": "INC-SAMPLE-002",
                "hospital_id": "HOS-SAMPLE-001",
                "victims_count": 1,
            },
            protected=True,
        )

    assert error.value.status_code == 422


def test_demo_incident_submission_is_session_local_and_marked_sample():
    session_state = {}
    client = DemoModeClient(session_state)
    result = client.post(
        "/api/incidents",
        {
            "accident_type": "Car collision",
            "victims_count": 1,
            "victims": [{"consciousness": "Unknown"}],
            "location": {"latitude": None, "longitude": None, "location_status": "missing"},
            "reporter_contact": {"phone_number": "0000000003", "name": "SAMPLE REPORTER"},
        },
    )["data"]

    assert result["incident_id"].startswith("INC-SAMPLE-")
    assert "SAMPLE" in result["emergency_instruction"] or "112" in result["emergency_instruction"]
    assert client.get("/api/incidents")["data"][0]["incident_id"] == result["incident_id"]
    assert session_state["_roadresq_demo_records"]["incidents"][0]["data_type"] == "simulated"


def test_demo_recommendations_preserve_missing_location_warning():
    client = DemoModeClient({})

    result = client.get("/api/incidents/INC-SAMPLE-002/recommendations", protected=True)["data"]

    assert result["recommendation_status"] == "location_missing"
    assert result["results"] == []


def test_demo_dispatch_workflows_mutate_only_fixture_state():
    state = {}
    client = DemoModeClient(state)
    communication = client.post(
        "/api/communications",
        {"incident_id": "INC-SAMPLE-001", "hospital_id": "HOS-SAMPLE-002"},
        protected=True,
    )["data"]
    communication_id = communication["communication_id"]
    client.patch(
        f"/api/communications/{communication_id}",
        {"readiness_status": "Confirmed"},
        protected=True,
    )
    call = client.post(
        f"/api/communications/{communication_id}/call-summary",
        {"call_status": "Answered", "call_summary": "SAMPLE dispatcher entry only."},
        protected=True,
    )["data"]
    assert call["readiness_status"] == "Confirmed"
    assert call["phone_call_required"] is False

    handover = client.post(
        "/api/handovers",
        {"incident_id": "INC-SAMPLE-001", "hospital_id": "HOS-SAMPLE-001", "victims_count": 1},
        protected=True,
    )["data"]
    completed = client.patch(
        f"/api/handovers/{handover['handover_id']}",
        {"handover_status": "Completed"},
        protected=True,
    )["data"]
    assert completed["handover_status"] == "Completed"

    assigned = client.patch(
        "/api/ambulances/AMB-SIM-001",
        {"availability_status": "Assigned", "assigned_incident_id": "INC-SAMPLE-001"},
        protected=True,
    )["data"]
    assert assigned["availability_status"] == "Assigned"
    assert state["_roadresq_demo_records"]["handovers"][0]["is_simulated"] is True


def test_live_client_selection_is_preserved_when_demo_mode_is_off():
    client = make_client(False, {})

    assert isinstance(client, RoadResQClient)
    assert getattr(client, "is_demo_mode", False) is False
