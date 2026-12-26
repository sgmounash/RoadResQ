from __future__ import annotations

import streamlit as st

from roadresq.api_client import APIError, RoadResQClient
from roadresq.pages.common import data, incident_options
from roadresq.ui import alert, page_header, section, show_api_error


def render(client: RoadResQClient) -> None:
    page_header("Ambulance management", "Review backend-recorded resource status and perform supported assignment or status changes.")
    if not client.dispatcher_configured:
        alert("Dispatcher API key required to view or manage ambulances.")
        return
    try:
        payload = client.get("/api/ambulances", protected=True, params={"skip": 0, "limit": 100})
        ambulances = data(payload)
        ambulances = ambulances if isinstance(ambulances, list) else []
        incidents = incident_options(client)
    except APIError as exc:
        show_api_error(str(exc), exc.status_code)
        return
    section("Fleet status")
    available = sum(row.get("availability_status") == "Available" for row in ambulances)
    assigned = sum(row.get("availability_status") == "Assigned" for row in ambulances)
    out = sum(row.get("availability_status") == "Out of service" for row in ambulances)
    cols = st.columns(3)
    cols[0].metric("Available", available)
    cols[1].metric("Assigned", assigned)
    cols[2].metric("Out of service", out)
    if ambulances:
        st.dataframe([{
            "Ambulance": row.get("ambulance_id", "Unknown"),
            "Type": row.get("ambulance_type", "Unknown"),
            "Status": row.get("availability_status", "Unknown"),
            "Assigned incident": row.get("assigned_incident_id") or "None",
            "Latitude": row.get("latitude") if row.get("latitude") is not None else "Unknown",
            "Longitude": row.get("longitude") if row.get("longitude") is not None else "Unknown",
            "Data type": row.get("data_type", "Unknown"),
        } for row in ambulances], use_container_width=True, hide_index=True)
        if any(row.get("is_simulated") for row in ambulances):
            alert("Ambulance records marked simulated are not live vehicles or GPS tracking.", "info")
    else:
        st.caption("No ambulance records were returned by the backend.")

    section("Update ambulance status")
    if not ambulances:
        st.caption("There are no records to update.")
        return
    chosen = st.selectbox("Ambulance", ambulances, format_func=lambda row: f"{row.get('ambulance_id')} · {row.get('availability_status', 'Unknown')}")
    current = chosen.get("availability_status", "Available")
    statuses = ["Available", "Assigned", "Out of service"]
    new_status = st.selectbox("New status", statuses, index=statuses.index(current) if current in statuses else 0)
    incident_id = None
    if new_status == "Assigned":
        if incidents:
            incident = st.selectbox("Incident to assign", incidents, format_func=lambda row: f"{row.get('incident_id')} · {row.get('incident_status', 'Unknown')}")
            incident_id = incident.get("incident_id")
        else:
            st.warning("No incident record is available for assignment.")
    if current == "Assigned" and new_status != "Assigned":
        alert("The backend does not allow an Assigned ambulance to be released through this endpoint.")
    if st.button("Save ambulance status", type="primary", disabled=(new_status == "Assigned" and not incidents)):
        if current == "Assigned" and new_status != "Assigned":
            st.error("Assigned ambulance cannot be released through this endpoint.")
            return
        body = {"availability_status": new_status, "assigned_incident_id": incident_id if new_status == "Assigned" else None}
        try:
            client.patch(f"/api/ambulances/{client.segment(str(chosen.get('ambulance_id')))}", body, protected=True)
            st.success("SIMULATED ambulance status updated in this session." if getattr(client, "is_demo_mode", False) else "Ambulance status updated.")
            st.rerun()
        except APIError as exc:
            show_api_error(str(exc), exc.status_code)
