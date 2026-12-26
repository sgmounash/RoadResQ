from __future__ import annotations

import pandas as pd
import streamlit as st

from roadresq.api_client import APIError, RoadResQClient
from roadresq.pages.common import data
from roadresq.ui import alert, content_brand, page_header, section, show_api_error, status_pill


def _list(client: RoadResQClient, path: str, params: dict | None = None) -> list[dict]:
    payload = client.get(path, protected=True, params=params)
    result = data(payload)
    return result if isinstance(result, list) else []


def _try_list(client: RoadResQClient, path: str, *, protected: bool, params: dict | None = None) -> tuple[list[dict] | None, APIError | None]:
    try:
        return _list(client, path, params) if protected else _public_list(client, path, params), None
    except APIError as exc:
        return None, exc


def _public_list(client: RoadResQClient, path: str, params: dict | None = None) -> list[dict]:
    result = data(client.get(path, protected=False, params=params))
    return result if isinstance(result, list) else []


def render(client: RoadResQClient) -> None:
    content_brand()
    is_demo = getattr(client, "is_demo_mode", False)
    page_header(
        "Dispatcher overview",
        "SAMPLE / SIMULATED session snapshot. No backend requests are made." if is_demo else "A current snapshot of records available from the RoadResQ coordination API.",
        "COMMAND CENTER · COIMBATORE",
    )
    if not client.dispatcher_configured:
        alert("Configure the dispatcher API key to load incident, ambulance, communication and handover records.")

    if client.dispatcher_configured:
        incidents, incidents_error = _try_list(client, "/api/incidents", protected=True, params={"skip": 0, "limit": 100})
        ambulances, ambulances_error = _try_list(client, "/api/ambulances", protected=True, params={"skip": 0, "limit": 100})
        communications, communications_error = _try_list(client, "/api/communications", protected=True, params={"skip": 0, "limit": 100})
    else:
        incidents = ambulances = communications = None
        incidents_error = ambulances_error = communications_error = None
    hospitals, hospitals_error = _try_list(client, "/api/hospitals", protected=False, params={"skip": 0, "limit": 100})
    handovers: list[dict] = []
    incidents_available = incidents is not None
    ambulances_available = ambulances is not None
    communications_available = communications is not None
    hospitals_available = hospitals is not None
    incidents = incidents or []
    ambulances = ambulances or []
    communications = communications or []
    hospitals = hospitals or []

    for name, error in (
        ("Incident records", incidents_error),
        ("Ambulance records", ambulances_error),
        ("Communication records", communications_error),
        ("Hospital records", hospitals_error),
    ):
        if error:
            st.caption(f"{name}: unavailable")
            show_api_error(str(error), error.status_code)

    # The API only exposes handovers per incident. Query the most recent incidents without inventing a global total.
    handovers_available = incidents_available
    if incidents_available and incidents:
        for incident in incidents[:12]:
            incident_id = incident.get("incident_id")
            if not incident_id:
                continue
            try:
                result = data(client.get(f"/api/handovers/{client.segment(str(incident_id))}", protected=True, params={"skip": 0, "limit": 20}))
                if isinstance(result, list):
                    handovers.extend(result)
            except APIError:
                handovers_available = False
                break

    available = sum(row.get("availability_status") == "Available" for row in ambulances)
    pending_handover = sum(row.get("handover_status") == "Pending" for row in handovers)
    backend_verification_ids: set[str] = set()
    incident_ids = [row.get("incident_id") for row in incidents[:20] if row.get("incident_id")]
    verification_available = incidents_available and client.dispatcher_configured
    verification_error: APIError | None = None
    if verification_available:
        for incident_id in incident_ids:
            try:
                detail = data(client.get(f"/api/incidents/{client.segment(str(incident_id))}", protected=True))
                if isinstance(detail, dict):
                    verification = detail.get("verification") or {}
                    # The current dispatcher detail response omits the submitted location.
                    # Count only the explicit server verification flag here.
                    if verification.get("required"):
                        backend_verification_ids.add(str(incident_id))
            except APIError as exc:
                verification_available = False
                verification_error = exc
                break

    local_location_ids = set(st.session_state.get("rr_local_location_pending", []))
    pending_verification_ids = backend_verification_ids | local_location_ids

    metrics = st.columns(4)
    metrics[0].metric("Incidents returned", len(incidents) if incidents_available else "Unavailable", help="Latest page returned by the API (maximum 100); no total-count endpoint is exposed.")
    metrics[1].metric("Available ambulances", available if ambulances_available else "Unavailable", help="Count among ambulance records returned by the API.")
    metrics[2].metric("Hospitals listed", len(hospitals) if hospitals_available else "Unavailable")
    metrics[3].metric("Pending handovers", pending_handover if handovers_available else "Unavailable", help="Across handover records fetched for the latest 12 listed incidents.")

    section("Current coordination signals")
    left, right = st.columns([1.1, 1])
    with left:
        with st.container(border=True):
            st.markdown("#### Verification attention")
            if pending_verification_ids:
                alert(f"{len(pending_verification_ids)} incident(s) need location/verification follow-up. This includes backend flags and missing-location reports submitted in this Streamlit session.")
            elif not client.dispatcher_configured:
                st.caption("Dispatcher authentication is needed to inspect backend verification fields.")
            elif verification_error:
                st.caption("Backend verification fields are unavailable for this snapshot.")
            elif not verification_available:
                st.caption("Backend verification fields are unavailable for this snapshot.")
            else:
                st.caption("No verification-required flags were returned for the latest incidents inspected.")
            st.markdown("#### Communication records")
            if not communications_available:
                st.caption("Communication record status is unavailable.")
            elif communications:
                sim_pending = sum(row.get("notification_status") == "Pending" for row in communications)
                st.write(f"{len(communications)} records returned · {sim_pending} pending notification statuses")
                alert("All communication records are simulated. RoadResQ does not send messages or place calls.", "info")
            else:
                st.caption("No communication records returned, or dispatcher data is unavailable.")
    with right:
        with st.container(border=True):
            st.markdown("#### System connection")
            if is_demo:
                alert("DEMO MODE: backend health was not checked; these are local sample records.", "info")
            else:
                try:
                    health = client.get("/health")
                    st.markdown(f"{status_pill(health.get('status', 'Unknown'))} &nbsp; API responded successfully", unsafe_allow_html=True)
                    st.caption(f"Service: {health.get('service', 'Unknown')}")
                except APIError as exc:
                    show_api_error(str(exc))
            st.markdown("#### Hospital capability coverage")
            if not hospitals_available:
                st.caption("Hospital capability data is unavailable.")
            elif hospitals:
                unknown = sum(any(row.get(key) is None for key in ("emergency_department", "trauma_care", "icu_available")) for row in hospitals)
                st.write(f"{unknown} of {len(hospitals)} listed records have at least one unknown capability.")
            else:
                st.caption("No hospital records returned by the backend.")

    section("Recent incidents")
    if incidents_available and incidents:
        table = [{
            "Incident": row.get("incident_id", "Unknown"),
            "Status": row.get("incident_status", "Unknown"),
            "Submitted": row.get("submitted_at") or "Unknown",
        } for row in incidents[:10]]
        st.dataframe(table, use_container_width=True, hide_index=True)
    elif incidents_available:
        st.caption("No incident records were returned by the backend.")
    else:
        st.caption("Incident records are unavailable until dispatcher access is configured and the API is reachable.")

    points = []
    for row in incidents:
        loc = row.get("location")
        if isinstance(loc, dict) and loc.get("latitude") is not None and loc.get("longitude") is not None:
            points.append({"latitude": loc["latitude"], "longitude": loc["longitude"]})
    for row in hospitals:
        if row.get("latitude") is not None and row.get("longitude") is not None:
            points.append({"latitude": row["latitude"], "longitude": row["longitude"]})
    if points:
        section("Known coordinate points")
        st.caption("SAMPLE fixture coordinates; no backend was contacted. This view does not show routes, live tracking, traffic or ETAs." if is_demo else "Map points use coordinates returned by the backend. This view does not show routes, live tracking, traffic or ETAs.")
        st.map(pd.DataFrame(points), latitude="latitude", longitude="longitude")
