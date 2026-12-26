def test_ambulance_list_requires_dispatcher_key(client):
    response = client.get("/api/ambulances")
    assert response.status_code == 401


def test_communication_list_requires_dispatcher_key(client):
    response = client.get("/api/communications")
    assert response.status_code == 401


def test_handover_list_requires_dispatcher_key(client):
    response = client.get("/api/handovers/INC-TEST-UNKNOWN")
    assert response.status_code == 401


def test_hospital_list_is_public(client):
    response = client.get("/api/hospitals")
    assert response.status_code == 200
