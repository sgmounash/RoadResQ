from __future__ import annotations

import streamlit as st

from roadresq.api_client import APIError, RoadResQClient
from roadresq.pages.common import data, hospital_options, incident_options
from roadresq.ui import alert, page_header, section, show_api_error


def render(client: RoadResQClient) -> None:
    page_header("Hospital handover", "Create and maintain prototype handover records using the backend’s victim-count validation.")
    alert("PROTOTYPE RECORD · No handover is transmitted to a hospital system.", "warning")
    if not client.dispatcher_configured:
        alert("Dispatcher API key required to view or create handovers.")
        return
    try:
        incidents = incident_options(client)
        hospitals = hospital_options(client)
    except APIError as exc:
        show_api_error(str(exc), exc.status_code)
        return
    if not incidents:
        st.caption("No incident records are available.")
        return
    section("Select incident")
    incident = st.selectbox("Incident", incidents, format_func=lambda row: f"{row.get('incident_id')} · {row.get('incident_status', 'Unknown')}")
    incident_id = str(incident.get("incident_id"))
    try:
        existing_payload = data(client.get(f"/api/handovers/{client.segment(incident_id)}", protected=True, params={"skip": 0, "limit": 100}))
        existing = existing_payload if isinstance(existing_payload, list) else []
    except APIError as exc:
        show_api_error(str(exc), exc.status_code)
        existing = []
    section("Existing handovers")
    if existing:
        st.dataframe([{
            "Handover": row.get("handover_id", "Unknown"),
            "Hospital": row.get("hospital_id", "Unknown"),
            "Victims": row.get("victims_count", "Unknown"),
            "Unconscious": row.get("unconscious_victims") if row.get("unconscious_victims") is not None else "Unknown",
            "Visible bleeding": row.get("visible_bleeding") if row.get("visible_bleeding") is not None else "Unknown",
            "Status": row.get("handover_status", "Unknown"),
            "Time": row.get("handover_time") or "Unknown",
        } for row in existing], use_container_width=True, hide_index=True)
        pending = [row for row in existing if row.get("handover_status") == "Pending"]
        if pending:
            section("Update pending handover")
            chosen = st.selectbox("Pending record", pending, format_func=lambda row: f"{row.get('handover_id')} · {row.get('hospital_id')}")
            update_status = st.selectbox("Handover status", ["Pending", "Completed", "Cancelled"], key="handover_status_update")
            if st.button("Save handover status", type="primary"):
                try:
                    client.patch(f"/api/handovers/{client.segment(str(chosen.get('handover_id')))}", {"handover_status": update_status}, protected=True)
                    st.success("SIMULATED handover status updated in this session." if getattr(client, "is_demo_mode", False) else "Handover status updated.")
                    st.rerun()
                except APIError as exc:
                    show_api_error(str(exc), exc.status_code)
    else:
        st.caption("No handover records were returned for this incident.")

    section("Create handover record")
    if not hospitals:
        st.caption("A hospital record is required to create a handover.")
        return
    with st.form("create_handover"):
        hospital = st.selectbox("Receiving hospital record", hospitals, format_func=lambda row: f"{row.get('hospital_name', 'Unknown')} · {row.get('hospital_id')}")
        victim_count = st.number_input("Victims included in this handover", min_value=1, step=1, value=1)
        use_unconscious = st.checkbox("Enter unconscious victim count")
        unconscious = st.number_input("Unconscious victims", min_value=0, step=1, value=0, disabled=not use_unconscious)
        use_bleeding = st.checkbox("Enter visible bleeding count")
        bleeding = st.number_input("Victims with visible bleeding", min_value=0, step=1, value=0, disabled=not use_bleeding)
        initial_status = st.selectbox("Initial status", ["Pending", "Completed"])
        create = st.form_submit_button("Create prototype handover", type="primary")
    if create:
        body = {
            "incident_id": incident_id,
            "hospital_id": hospital["hospital_id"],
            "victims_count": int(victim_count),
            "handover_status": initial_status,
        }
        if use_unconscious:
            body["unconscious_victims"] = int(unconscious)
        if use_bleeding:
            body["visible_bleeding"] = int(bleeding)
        try:
            client.post("/api/handovers", body, protected=True)
            st.success("Prototype handover record created.")
            st.rerun()
        except APIError as exc:
            # Preserve the backend's own validation text, including unknown or exceeded victim counts.
            show_api_error(str(exc), exc.status_code)
