from __future__ import annotations

import streamlit as st

from roadresq.api_client import APIError, RoadResQClient
from roadresq.pages.common import data, hospital_options, incident_options
from roadresq.ui import alert, page_header, section, show_api_error


def render(client: RoadResQClient) -> None:
    page_header("Emergency communications", "Maintain simulated notification records and dispatcher-entered call summaries.")
    alert("SIMULATED ONLY · RoadResQ does not send SMS, place phone calls or automatically contact hospitals.", "danger")
    if not client.dispatcher_configured:
        alert("Dispatcher API key required to view or manage communication records.")
        return
    try:
        payload = client.get("/api/communications", protected=True, params={"skip": 0, "limit": 100})
        communications = data(payload)
        communications = communications if isinstance(communications, list) else []
    except APIError as exc:
        show_api_error(str(exc), exc.status_code)
        return
    section("Communication ledger")
    if communications:
        st.dataframe([{
            "Communication ID": row.get("communication_id", "Unknown"),
            "Incident": row.get("incident_id", "Unknown"),
            "Hospital": row.get("hospital_id", "Unknown"),
            "Delivery mode": "SIMULATED",
            "Notification status": row.get("notification_status", "Unknown"),
            "Call status": row.get("call_status") or "Unknown",
            "Readiness": row.get("readiness_status", "Unknown"),
            "Call attempts": row.get("call_attempts", 0),
        } for row in communications], use_container_width=True, hide_index=True)
    else:
        st.caption("No communication records were returned.")

    section("Create simulated communication record")
    try:
        incidents, hospitals = incident_options(client), hospital_options(client)
    except APIError as exc:
        show_api_error(str(exc), exc.status_code)
        return
    if incidents and hospitals:
        with st.form("create_communication"):
            incident = st.selectbox("Incident", incidents, format_func=lambda row: f"{row.get('incident_id')} · {row.get('incident_status', 'Unknown')}")
            hospital = st.selectbox("Hospital", hospitals, format_func=lambda row: f"{row.get('hospital_name', 'Unknown')} · {row.get('hospital_id')}")
            create = st.form_submit_button("Create simulated record", type="primary")
        if create:
            try:
                client.post("/api/communications", {"incident_id": incident["incident_id"], "hospital_id": hospital["hospital_id"]}, protected=True)
                st.success("Simulated communication record created. No message was sent.")
                st.rerun()
            except APIError as exc:
                show_api_error(str(exc), exc.status_code)
    else:
        st.caption("An incident and hospital record are needed to create a communication record.")

    section("Record dispatcher action")
    if not communications:
        st.caption("Create or load a communication record before updating it.")
        return
    selected = st.selectbox("Communication", communications, format_func=lambda row: f"{row.get('communication_id')} · {row.get('incident_id')} · {row.get('notification_status', 'Unknown')}")
    communication_id = str(selected.get("communication_id"))
    action = st.radio("Action", ["Notification status", "Call summary"], horizontal=True)
    if action == "Notification status":
        status = st.selectbox("Allowed record status", ["Pending", "Failed"])
        if st.button("Save simulated notification status", type="primary"):
            try:
                client.patch(f"/api/communications/{client.segment(communication_id)}", {"notification_status": status}, protected=True)
                st.success("Simulated status record updated.")
                st.rerun()
            except APIError as exc:
                show_api_error(str(exc), exc.status_code)
        st.caption("The backend rejects Sent and Acknowledged because there is no verified delivery or acknowledgement integration.")
    else:
        with st.form("call_summary_form"):
            call_status = st.selectbox("Call status entry", ["Answered", "No answer", "Busy"])
            summary = st.text_area("Dispatcher-entered summary", max_chars=2000, placeholder="Record the dispatcher’s note. Do not imply RoadResQ placed the call.")
            save = st.form_submit_button("Save call record", type="primary")
        if save:
            if not summary.strip():
                st.error("Call summary is required.")
            else:
                try:
                    client.post(f"/api/communications/{client.segment(communication_id)}/call-summary", {"call_status": call_status, "call_summary": summary.strip()}, protected=True)
                    st.success("Dispatcher-entered call record saved. This does not verify that a call occurred.")
                    st.rerun()
                except APIError as exc:
                    show_api_error(str(exc), exc.status_code)
