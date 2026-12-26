def test_public_root(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["success"] is True


def test_public_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_incident_list_requires_api_key(client):
    response = client.get("/api/incidents")
    assert response.status_code == 401


def test_incident_list_accepts_dispatcher_key(client, dispatcher_headers):
    response = client.get(
        "/api/incidents",
        headers=dispatcher_headers,
    )
    assert response.status_code == 200
    assert "data" in response.json()
def valid_incident_payload():
    return {
        "accident_type": "Car collision",
        "victims_count": 1,
        "victims": [],
        "additional_information": "SIMULATED TEST INCIDENT",
        "reporter_contact": {
            "phone_number": "9000000001"
        }
    }


def test_create_incident_success(client):
    response = client.post(
        "/api/incidents",
        json=valid_incident_payload()
    )

    assert response.status_code == 201

    data = response.json()["data"]

    assert data["incident_id"].startswith("INC-")
    assert data["incident_status"] == "Reported"
    assert "CALL 112 IMMEDIATELY" in data["emergency_instruction"]


def test_create_incomplete_incident(client):
    payload = valid_incident_payload()
    payload["victims_count"] = None
    payload["accident_type"] = "Unknown"

    response = client.post("/api/incidents", json=payload)

    assert response.status_code == 201


def test_create_incident_without_reporter_phone(client):
    payload = valid_incident_payload()
    payload["reporter_contact"] = {}

    response = client.post("/api/incidents", json=payload)

    assert response.status_code == 422


def test_create_incident_with_invalid_accident_type(client):
    payload = valid_incident_payload()
    payload["accident_type"] = "Invalid accident"

    response = client.post("/api/incidents", json=payload)

    assert response.status_code == 422


def test_create_incident_with_invalid_victim_count(client):
    payload = valid_incident_payload()
    payload["victims_count"] = 0

    response = client.post("/api/incidents", json=payload)

    assert response.status_code == 422


def test_other_accident_requires_description(client):
    payload = valid_incident_payload()
    payload["accident_type"] = "Other"

    response = client.post("/api/incidents", json=payload)

    assert response.status_code == 422
