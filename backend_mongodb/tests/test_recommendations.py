from unittest.mock import patch

import pytest

from app.services.recommendation_service import (
    _distance_km,
    recommend_hospitals,
)


def test_haversine_same_location_is_zero():
    assert _distance_km(11.0168, 76.9558, 11.0168, 76.9558) == 0


def test_haversine_distance_is_positive():
    distance = _distance_km(11.0168, 76.9558, 11.0268, 76.9558)
    assert distance > 0


def test_recommendation_rejects_invalid_radius():
    with pytest.raises(ValueError):
        recommend_hospitals("INC-TEST", radius_km=0)


def test_recommendation_rejects_invalid_limit():
    with pytest.raises(ValueError):
        recommend_hospitals("INC-TEST", limit=101)


def test_recommendation_rejects_unknown_incident():
    with patch(
        "app.services.recommendation_service.get_database"
    ) as mock_db:
        mock_db.return_value.incidents.find_one.return_value = None

        with pytest.raises(ValueError, match="Incident not found"):
            recommend_hospitals("INC-NOT-FOUND")


def test_recommendation_handles_missing_location():
    with patch(
        "app.services.recommendation_service.get_database"
    ) as mock_db:
        mock_db.return_value.incidents.find_one.return_value = {
            "incident_id": "INC-TEST",
            "reporter_submission": {"location": None},
        }

        result = recommend_hospitals("INC-TEST")

        assert result["recommendation_status"] == "location_missing"
        assert result["results"] == []


def test_recommendation_preserves_unknown_capabilities():
    hospital = {
        "hospital_id": "HOS-TEST",
        "hospital_name": "Test Hospital",
        "latitude": 11.0168,
        "longitude": 76.9558,
        "emergency_department": None,
        "trauma_care": None,
        "icu_available": None,
        "data_type": "simulated",
    }

    with patch(
        "app.services.recommendation_service.get_database"
    ) as mock_db:
        db = mock_db.return_value
        db.incidents.find_one.return_value = {
            "incident_id": "INC-TEST",
            "reporter_submission": {
                "location": {"latitude": 11.0168, "longitude": 76.9558}
            },
        }
        db.hospitals.find.return_value = [hospital]

        result = recommend_hospitals("INC-TEST")

        hospital_result = result["results"][0]

        assert hospital_result["capabilities"]["icu_available"] is None
        assert "icu_available" in hospital_result["unknown_capabilities"]
        assert hospital_result["availability"] == "Unknown"
