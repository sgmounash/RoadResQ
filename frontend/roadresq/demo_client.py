from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from math import asin, cos, radians, sin, sqrt
from typing import Any, MutableMapping
from urllib.parse import unquote, urlsplit

from roadresq.api_client import APIError, RoadResQClient
from roadresq.demo_data import EMERGENCY_INSTRUCTION, INITIAL_DEMO_DATA, SIMULATION_NOTICE

_STATE_KEY = "_roadresq_demo_records"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _envelope(data: Any, message: str | None = None) -> dict[str, Any]:
    result: dict[str, Any] = {"success": True, "data": deepcopy(data)}
    if message:
        result["message"] = message
    return result


class DemoModeClient:
    """Session-local API-shaped fixture. It never opens a network connection."""

    is_demo_mode = True

    def __init__(self, session_state: MutableMapping[str, Any] | None = None):
        self.session_state = session_state if session_state is not None else {}
        if _STATE_KEY not in self.session_state:
            self.session_state[_STATE_KEY] = deepcopy(INITIAL_DEMO_DATA)
        self.store: dict[str, list[dict[str, Any]]] = self.session_state[_STATE_KEY]

    @property
    def dispatcher_configured(self) -> bool:
        # Demo pages use the same UI as dispatcher pages, but this is not real auth.
        return True

    @staticmethod
    def segment(value: str) -> str:
        from urllib.parse import quote

        return quote(value, safe="")

    @staticmethod
    def _limit(rows: list[dict[str, Any]], params: dict[str, Any] | None) -> list[dict[str, Any]]:
        params = params or {}
        skip = max(0, int(params.get("skip", 0)))
        limit = min(100, max(1, int(params.get("limit", 20))))
        return deepcopy(rows[skip : skip + limit])

    def _incident(self, incident_id: str) -> dict[str, Any] | None:
        return next((row for row in self.store["incidents"] if row["incident_id"] == incident_id), None)

    def _hospital(self, hospital_id: str) -> dict[str, Any] | None:
        return next((row for row in self.store["hospitals"] if row["hospital_id"] == hospital_id), None)

    def _ambulance(self, ambulance_id: str) -> dict[str, Any] | None:
        return next((row for row in self.store["ambulances"] if row["ambulance_id"] == ambulance_id), None)

    def _communication(self, communication_id: str) -> dict[str, Any] | None:
        return next((row for row in self.store["communications"] if row["communication_id"] == communication_id), None)

    def _handover(self, handover_id: str) -> dict[str, Any] | None:
        return next((row for row in self.store["handovers"] if row["handover_id"] == handover_id), None)

    def get(
        self,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        protected: bool = False,
    ) -> dict[str, Any]:
        route = unquote(urlsplit(path).path)
        if route == "/health":
            return {"success": True, "status": "demo_only", "service": "RoadResQ SAMPLE fixture"}
        if route == "/api/incidents":
            rows = [
                {"incident_id": row["incident_id"], "incident_status": row["incident_status"], "submitted_at": row["submitted_at"]}
                for row in self.store["incidents"]
            ]
            return _envelope(self._limit(rows, params))
        if route == "/api/ambulances":
            return _envelope(self._limit(self.store["ambulances"], params))
        if route == "/api/hospitals":
            return _envelope(self._limit(self.store["hospitals"], params))
        if route == "/api/communications":
            incident_id = (params or {}).get("incident_id")
            rows = [row for row in self.store["communications"] if not incident_id or row["incident_id"] == incident_id]
            rows.sort(key=lambda row: row.get("created_at", ""), reverse=True)
            return _envelope([self._communication_response(row) for row in self._limit(rows, params)])
        if route.startswith("/api/handovers/"):
            incident_id = route.removeprefix("/api/handovers/")
            rows = [row for row in self.store["handovers"] if row["incident_id"] == incident_id]
            rows.sort(key=lambda row: row.get("created_at", ""), reverse=True)
            return _envelope([self._handover_response(row) for row in self._limit(rows, params)])
        if route.startswith("/api/incidents/") and route.endswith("/recommendations"):
            incident_id = route.removeprefix("/api/incidents/").removesuffix("/recommendations").strip("/")
            return self._recommendations(incident_id, params)
        if route.startswith("/api/incidents/"):
            incident_id = route.removeprefix("/api/incidents/")
            incident = self._incident(incident_id)
            if incident is None:
                raise APIError("Incident not found.", 404)
            report = incident.get("reporter_submission", {})
            return _envelope({
                "incident_id": incident_id,
                "incident_status": incident["incident_status"],
                "reporter_contact": report.get("reporter_contact", {}),
                "dispatcher_follow_up": incident.get("dispatcher_follow_up", {}),
                "data_type": "simulated",
                "source": "RoadResQ SAMPLE demo fixture",
                "verification": incident.get("verification", {}),
                "assessment": incident.get("assessment", {"status": "not_configured", "history": []}),
            })
        if route == "/api/hospitals/nearby":
            return self._nearby_hospitals(params or {})
        if route.startswith("/api/hospitals/"):
            hospital_id = route.removeprefix("/api/hospitals/")
            hospital = self._hospital(hospital_id)
            if hospital is None:
                raise APIError("Hospital not found.", 404)
            return _envelope(hospital)
        raise APIError(f"Demo fixture has no response for GET {route}.", 404)

    def post(
        self,
        path: str,
        body: dict[str, Any],
        *,
        protected: bool = False,
        **_: Any,
    ) -> dict[str, Any]:
        route = unquote(urlsplit(path).path)
        if route == "/api/incidents":
            return self._create_incident(body)
        if route == "/api/communications":
            return self._create_communication(body)
        if route == "/api/handovers":
            return self._create_handover(body)
        if route.startswith("/api/communications/") and route.endswith("/call-summary"):
            communication_id = route.removeprefix("/api/communications/").removesuffix("/call-summary").strip("/")
            return self._add_call_summary(communication_id, body)
        raise APIError(f"Demo fixture has no response for POST {route}.", 404)

    def patch(
        self,
        path: str,
        body: dict[str, Any],
        *,
        protected: bool = False,
        **_: Any,
    ) -> dict[str, Any]:
        route = unquote(urlsplit(path).path)
        if route.startswith("/api/incidents/"):
            return self._update_incident(route.removeprefix("/api/incidents/"), body)
        if route.startswith("/api/ambulances/"):
            return self._update_ambulance(route.removeprefix("/api/ambulances/"), body)
        if route.startswith("/api/communications/"):
            return self._update_communication(route.removeprefix("/api/communications/"), body)
        if route.startswith("/api/handovers/"):
            return self._update_handover(route.removeprefix("/api/handovers/"), body)
        raise APIError(f"Demo fixture has no response for PATCH {route}.", 404)

    def _create_incident(self, body: dict[str, Any]) -> dict[str, Any]:
        accident_type = body.get("accident_type", "Unknown")
        allowed_types = {"Two-wheeler collision", "Car collision", "Multi-vehicle collision", "Pedestrian accident", "Vehicle rollover", "Other", "Unknown"}
        if accident_type not in allowed_types:
            raise APIError("Unsupported accident type.", 422)
        if accident_type == "Other" and not body.get("other_accident_description"):
            raise APIError("Provide a short description when accident type is Other.", 422)
        contact = body.get("reporter_contact") or {}
        phone = str(contact.get("phone_number", "")).strip()
        if not 5 <= len(phone) <= 25:
            raise APIError("Reporter phone number must contain between 5 and 25 characters.", 422)
        count = body.get("victims_count")
        victims = body.get("victims", [])
        if count is None and victims:
            raise APIError("Do not create individual victim records when total count is unknown.", 422)
        if count is not None and len(victims) > count:
            raise APIError("Victim entries cannot exceed the reported victim count.", 422)

        number = len(self.store["incidents"]) + 1
        incident_id = f"INC-SAMPLE-{number:03d}"
        submitted_at = _now()
        report = deepcopy(body)
        report["submitted_at"] = submitted_at
        location = report.get("location") or {}
        location_missing = location.get("latitude") is None or location.get("longitude") is None or location.get("location_status") in ("missing", "uncertain")
        incident = {
            "incident_id": incident_id,
            "incident_status": "Reported",
            "submitted_at": submitted_at,
            "reporter_submission": report,
            "dispatcher_follow_up": {},
            "verification": {"required": location_missing, "flags": ["Location verification required"] if location_missing else []},
            "assessment": {"status": "not_configured", "history": []},
            "data_type": "simulated",
            "source": "RoadResQ SAMPLE demo submission",
        }
        self.store["incidents"].insert(0, incident)
        public = {
            "incident_id": incident_id,
            "accident_type": accident_type,
            "victims_count": count,
            "location": report.get("location"),
            "incident_status": "Reported",
            "submitted_at": submitted_at,
            "emergency_instruction": EMERGENCY_INSTRUCTION,
        }
        return _envelope(public, "SAMPLE incident created in this Streamlit session only.")

    def _create_communication(self, body: dict[str, Any]) -> dict[str, Any]:
        incident_id, hospital_id = body.get("incident_id"), body.get("hospital_id")
        if not self._incident(str(incident_id)):
            raise APIError("Incident not found.", 404)
        if not self._hospital(str(hospital_id)):
            raise APIError("Hospital not found.", 404)
        number = len(self.store["communications"]) + 1
        now = _now()
        record = {
            "communication_id": f"COM-SIM-{number:03d}",
            "incident_id": incident_id,
            "hospital_id": hospital_id,
            "delivery_mode": "simulated",
            "notification_status": "Pending",
            "notification_time": None,
            "acknowledgement_time": None,
            "phone_call_required": True,
            "call_status": None,
            "call_summary": None,
            "call_attempts": 0,
            "readiness_status": "Unknown",
            "readiness_updated_at": None,
            "created_at": now,
            "status_history": [{"event": "SAMPLE communication record created", "status": "Pending", "created_at": now}],
            "data_type": "simulated",
            "source": "RoadResQ SAMPLE demo action",
            "is_simulated": True,
            "notice": SIMULATION_NOTICE,
        }
        self.store["communications"].insert(0, record)
        return _envelope(self._communication_response(record), "Simulated communication record created. No message was sent.")

    def _add_call_summary(self, communication_id: str, body: dict[str, Any]) -> dict[str, Any]:
        record = self._communication(communication_id)
        if record is None:
            raise APIError("Communication not found.", 404)
        if record.get("call_attempts", 0) >= 20:
            raise APIError("Maximum of 20 call attempts reached.", 409)
        if body.get("call_status") not in {"Answered", "No answer", "Busy"} or not str(body.get("call_summary", "")).strip():
            raise APIError("A valid call status and summary are required.", 422)
        now = _now()
        record.update({
            "call_status": body["call_status"],
            "call_summary": body["call_summary"],
            "phone_call_required": body["call_status"] != "Answered",
            "call_attempts": record.get("call_attempts", 0) + 1,
        })
        record.setdefault("call_history", []).append({"call_status": body["call_status"], "call_summary": body["call_summary"], "recorded_at": now})
        return _envelope(self._communication_response(record), "SIMULATED dispatcher-entered call record. No call was placed by RoadResQ.")

    def _create_handover(self, body: dict[str, Any]) -> dict[str, Any]:
        incident = self._incident(str(body.get("incident_id")))
        if incident is None:
            raise APIError("Incident not found.", 422)
        if self._hospital(str(body.get("hospital_id"))) is None:
            raise APIError("Hospital not found.", 422)
        reported_count = incident.get("reporter_submission", {}).get("victims_count")
        if reported_count is None:
            raise APIError("Incident victim count is unknown. Dispatcher verification is required.", 422)
        victim_count = body.get("victims_count", 0)
        if victim_count > reported_count:
            raise APIError("Handover victim count exceeds the reported incident count.", 422)
        for field in ("unconscious_victims", "visible_bleeding"):
            value = body.get(field)
            if value is not None and value > victim_count:
                raise APIError(f"{field} cannot exceed handover victims_count.", 422)
        now = _now()
        number = len(self.store["handovers"]) + 1
        record = {
            "handover_id": f"HND-SIM-{number:03d}",
            "incident_id": body["incident_id"],
            "hospital_id": body["hospital_id"],
            "victims_count": victim_count,
            "unconscious_victims": body.get("unconscious_victims"),
            "visible_bleeding": body.get("visible_bleeding"),
            "handover_status": body.get("handover_status", "Pending"),
            "handover_time": now if body.get("handover_status") == "Completed" else None,
            "created_at": now,
            "is_simulated": True,
            "notice": "PROTOTYPE RECORD. No hospital system received this handover.",
        }
        self.store["handovers"].insert(0, record)
        return _envelope(self._handover_response(record), "SAMPLE prototype handover created in this Streamlit session only.")

    def _update_incident(self, incident_id: str, body: dict[str, Any]) -> dict[str, Any]:
        incident = self._incident(incident_id)
        if incident is None:
            raise APIError("Incident not found.", 404)
        incident["incident_status"] = body.get("incident_status", incident["incident_status"])
        if body.get("dispatcher_follow_up"):
            incident.setdefault("dispatcher_follow_up", {}).update(body["dispatcher_follow_up"])
        if body.get("verification"):
            incident.setdefault("verification", {}).update(body["verification"])
        return self.get(f"/api/incidents/{incident_id}", protected=True)

    def _update_ambulance(self, ambulance_id: str, body: dict[str, Any]) -> dict[str, Any]:
        ambulance = self._ambulance(ambulance_id)
        if ambulance is None:
            raise APIError("Ambulance not found.", 404)
        status = body.get("availability_status")
        incident_id = body.get("assigned_incident_id")
        if status == "Assigned":
            if not incident_id:
                raise APIError("An incident ID is required for assignment.", 422)
            if self._incident(str(incident_id)) is None:
                raise APIError("Incident not found.", 404)
            if ambulance["availability_status"] != "Available" or ambulance.get("assigned_incident_id") is not None:
                raise APIError("Ambulance is unavailable or already assigned.", 409)
            ambulance.update({"availability_status": "Assigned", "assigned_incident_id": incident_id})
        else:
            if incident_id is not None:
                raise APIError("Available or out-of-service ambulance cannot have an incident ID.", 422)
            if ambulance["availability_status"] == "Assigned":
                raise APIError("Assigned ambulance cannot be released through this endpoint.", 409)
            if status not in ("Available", "Out of service"):
                raise APIError("Unsupported ambulance status.", 422)
            ambulance.update({"availability_status": status, "assigned_incident_id": None})
        return _envelope(ambulance)

    def _update_communication(self, communication_id: str, body: dict[str, Any]) -> dict[str, Any]:
        record = self._communication(communication_id)
        if record is None:
            raise APIError("Communication not found.", 404)
        if not body:
            raise APIError("At least one update field is required.", 422)
        status = body.get("notification_status")
        if status in ("Sent", "Acknowledged"):
            message = "A simulated notification cannot be marked as actually sent." if status == "Sent" else "An acknowledgement must not be recorded without verified evidence."
            raise APIError(message, 422)
        record.update(body)
        if "readiness_status" in body:
            record["readiness_updated_at"] = _now()
        return _envelope(self._communication_response(record))

    def _update_handover(self, handover_id: str, body: dict[str, Any]) -> dict[str, Any]:
        record = self._handover(handover_id)
        if record is None or record.get("handover_status") != "Pending":
            raise APIError("Handover not found or no longer pending.", 404)
        if not body:
            raise APIError("At least one update field is required.", 409)
        record.update(body)
        if body.get("handover_status") == "Completed":
            record["handover_time"] = _now()
        elif body.get("handover_status") == "Cancelled":
            record["handover_time"] = None
        return _envelope(self._handover_response(record))

    def _nearby_hospitals(self, params: dict[str, Any]) -> dict[str, Any]:
        latitude, longitude = params.get("latitude"), params.get("longitude")
        if latitude is None or longitude is None:
            raise APIError("latitude and longitude are required.", 422)
        latitude, longitude = float(latitude), float(longitude)
        radius_km = float(params.get("radius_km", 25))
        if not -90 <= latitude <= 90 or not -180 <= longitude <= 180 or not 0 < radius_km <= 500:
            raise APIError("Coordinates or radius are outside the allowed range.", 422)
        rows = []
        for hospital in self.store["hospitals"]:
            if hospital.get("latitude") is None or hospital.get("longitude") is None:
                continue
            distance = self._distance_km(latitude, longitude, hospital["latitude"], hospital["longitude"])
            if distance <= radius_km:
                rows.append({**deepcopy(hospital), "distance_km": round(distance, 2)})
        rows.sort(key=lambda row: row["distance_km"])
        limit = min(100, max(1, int(params.get("limit", 20))))
        return {"success": True, "distance_type": "straight_line_km", "data": rows[:limit]}

    @staticmethod
    def _communication_response(record: dict[str, Any]) -> dict[str, Any]:
        return {
            "communication_id": record["communication_id"],
            "incident_id": record["incident_id"],
            "hospital_id": record["hospital_id"],
            "delivery_mode": "simulated",
            "notification_status": record["notification_status"],
            "notification_time": record.get("notification_time"),
            "acknowledgement_time": record.get("acknowledgement_time"),
            "phone_call_required": record["phone_call_required"],
            "call_status": record.get("call_status"),
            "call_summary": record.get("call_summary"),
            "call_attempts": record.get("call_attempts", 0),
            "readiness_status": record.get("readiness_status", "Unknown"),
            "readiness_updated_at": record.get("readiness_updated_at"),
            "is_simulated": True,
            "notice": SIMULATION_NOTICE,
        }

    @staticmethod
    def _handover_response(record: dict[str, Any]) -> dict[str, Any]:
        return {
            "handover_id": record["handover_id"],
            "incident_id": record["incident_id"],
            "hospital_id": record["hospital_id"],
            "victims_count": record["victims_count"],
            "unconscious_victims": record.get("unconscious_victims"),
            "visible_bleeding": record.get("visible_bleeding"),
            "handover_status": record["handover_status"],
            "handover_time": record.get("handover_time"),
            "is_simulated": True,
            "notice": "PROTOTYPE RECORD. No hospital system received this handover.",
        }

    def _recommendations(self, incident_id: str, params: dict[str, Any] | None) -> dict[str, Any]:
        incident = self._incident(incident_id)
        if incident is None:
            raise APIError("Incident not found.", 404)
        location = incident.get("reporter_submission", {}).get("location") or {}
        if location.get("latitude") is None or location.get("longitude") is None:
            result = {
                "incident_id": incident_id,
                "recommendation_status": "location_missing",
                "message": "Verify incident location before ranking hospitals.",
                "distance_method": "Haversine straight-line distance",
                "results": [],
            }
            return _envelope(result)
        radius = float((params or {}).get("radius_km", 50))
        distances = {"HOS-SAMPLE-001": 0.0, "HOS-SAMPLE-002": 2.4, "HOS-SAMPLE-003": 3.1}
        results = []
        for hospital in self.store["hospitals"]:
            distance = distances.get(hospital["hospital_id"], 9.9)
            if distance > radius:
                continue
            capabilities = {key: hospital.get(key) for key in ("emergency_department", "trauma_care", "icu_available")}
            results.append({
                "hospital_id": hospital["hospital_id"],
                "hospital_name": hospital["hospital_name"],
                "distance_km": distance,
                "distance_method": "Haversine straight-line; not road distance",
                "capabilities": capabilities,
                "unknown_capabilities": [key for key, value in capabilities.items() if value is None],
                "availability": "Unknown",
                "readiness": "Unknown",
                "data_type": "simulated",
                "capability_data_type": "simulated",
                "ranking_explanation": "SAMPLE fixture ordered by approximate straight-line distance only. Not a clinical suitability or availability assessment.",
                "dispatcher_confirmation_required": True,
            })
        results.sort(key=lambda row: row["distance_km"])
        result = {
            "incident_id": incident_id,
            "recommendation_status": "prototype_distance_ranking",
            "message": "SAMPLE distance-ranked records only. Verify capabilities and availability with the hospital.",
            "distance_method": "Haversine straight-line distance; no road routing",
            "results": results,
        }
        return _envelope(result)

    @staticmethod
    def _distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        earth_radius_km = 6371.0
        d_lat, d_lon = radians(lat2 - lat1), radians(lon2 - lon1)
        value = sin(d_lat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(d_lon / 2) ** 2
        return 2 * earth_radius_km * asin(sqrt(min(1.0, value)))


def make_client(demo_mode: bool, session_state: MutableMapping[str, Any] | None = None) -> DemoModeClient | RoadResQClient:
    """Select an offline fixture client or the unchanged live HTTP client."""
    return DemoModeClient(session_state) if demo_mode else RoadResQClient()
