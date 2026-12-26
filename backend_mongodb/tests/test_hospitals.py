from app.database.connection import get_database


def test_hospital_list(client):
    db = get_database()

    # Remove only malformed synthetic test records from the test database.
    db.hospitals.delete_many({
        "hospital_id": {"$regex": "^HOS-TEST-"},
        "hospital_name": {"$exists": False},
    })

    response = client.get("/api/hospitals")
    assert response.status_code == 200
    assert "data" in response.json()


def test_hospital_nearby_requires_coordinates(client):
    response = client.get("/api/hospitals/nearby")
    assert response.status_code in (400, 422)


def test_hospital_nearby_accepts_coordinates(client):
    response = client.get(
        "/api/hospitals/nearby",
        params={
            "latitude": 11.0168,
            "longitude": 76.9558
        }
    )

    assert response.status_code == 200
    assert "data" in response.json()


def test_hospital_detail_unknown_id(client):
    response = client.get("/api/hospitals/HOS-DOESNOTEXIST")
    assert response.status_code == 404
