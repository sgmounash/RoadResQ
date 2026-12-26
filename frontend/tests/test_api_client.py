from __future__ import annotations

import pytest
import requests

from roadresq.api_client import APIError, RoadResQClient


class Response:
    def __init__(self, status_code=200, payload=None):
        self.status_code = status_code
        self.ok = 200 <= status_code < 300
        self.payload = payload or {}

    def json(self):
        return self.payload


class Session:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def request(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        return self.response


class FailingSession:
    def __init__(self, failure):
        self.failure = failure

    def request(self, *args, **kwargs):
        raise self.failure


def test_protected_request_sends_api_key_header():
    session = Session(Response(payload={"success": True}))
    client = RoadResQClient("http://localhost:8001", "unit-test-key", session=session)

    result = client.get("/api/incidents", protected=True)

    assert result["success"] is True
    assert session.calls[0][1]["headers"]["X-API-Key"] == "unit-test-key"


def test_protected_request_without_key_does_not_send_request():
    session = Session(Response())
    client = RoadResQClient("http://localhost:8001", "", session=session)

    with pytest.raises(APIError, match="Dispatcher access is not configured"):
        client.get("/api/incidents", protected=True)

    assert session.calls == []


def test_fastapi_validation_errors_are_renderable():
    session = Session(Response(422, {"detail": [{"loc": ["body", "victims_count"], "msg": "Input should be greater than or equal to 1"}]}))
    client = RoadResQClient("http://localhost:8001", "unit-test-key", session=session)

    with pytest.raises(APIError, match="victims_count: Input should be greater") as exc_info:
        client.post("/api/handovers", {"victims_count": 0}, protected=True)

    assert exc_info.value.status_code == 422


def test_detail_error_is_preserved():
    session = Session(Response(422, {"detail": "Incident victim count is unknown. Dispatcher verification is required."}))
    client = RoadResQClient("http://localhost:8001", "unit-test-key", session=session)

    with pytest.raises(APIError, match="Incident victim count is unknown"):
        client.post("/api/handovers", {}, protected=True)


def test_path_segment_is_url_encoded():
    assert RoadResQClient.segment("INC / 1") == "INC%20%2F%201"


@pytest.mark.parametrize(
    ("failure", "message"),
    [
        (requests.Timeout(), "request timed out"),
        (requests.ConnectionError(), "Cannot connect to the RoadResQ API"),
    ],
)
def test_connection_failures_have_actionable_messages(failure, message):
    client = RoadResQClient("http://localhost:8001", session=FailingSession(failure))

    with pytest.raises(APIError, match=message):
        client.get("/health")


def test_non_fastapi_error_envelope_message_is_preserved():
    session = Session(Response(503, {"error": {"message": "The database service is temporarily unavailable."}}))
    client = RoadResQClient("http://localhost:8001", session=session)

    with pytest.raises(APIError, match="database service is temporarily unavailable") as exc_info:
        client.get("/health")

    assert exc_info.value.status_code == 503
