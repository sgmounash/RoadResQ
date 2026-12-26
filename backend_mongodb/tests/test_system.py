def test_root_endpoint(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["success"] is True
    assert response.json()["prototype"] is True


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_openapi_documentation_is_available(client):
    response = client.get("/openapi.json")
    assert response.status_code == 200
    assert response.json()["info"]["title"] == "RoadResQ API"
