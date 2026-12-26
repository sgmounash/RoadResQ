from __future__ import annotations

import streamlit as st

from roadresq.api_client import APIError, RoadResQClient
from roadresq.pages.common import data
from roadresq.ui import alert, page_header, section, show_api_error


def render(client: RoadResQClient) -> None:
    page_header("Hospital readiness", "Review and update dispatcher-entered readiness fields on simulated communication records.")
    alert("Readiness is a manually entered prototype status. It is not live hospital capacity or verified bed availability.", "warning")
    if not client.dispatcher_configured:
        alert("Dispatcher API key required to view or update readiness records.")
        return
    try:
        result = data(client.get("/api/communications", protected=True, params={"skip": 0, "limit": 100}))
        communications = result if isinstance(result, list) else []
    except APIError as exc:
        show_api_error(str(exc), exc.status_code)
        return
    section("Readiness ledger")
    if communications:
        st.dataframe([{
            "Record": row.get("communication_id", "Unknown"),
            "Incident": row.get("incident_id", "Unknown"),
            "Hospital": row.get("hospital_id", "Unknown"),
            "Readiness status": row.get("readiness_status", "Unknown"),
            "Updated": row.get("readiness_updated_at") or "Unknown",
            "Mode": "SIMULATED",
        } for row in communications], use_container_width=True, hide_index=True)
    else:
        st.caption("No communication/readiness records were returned.")
        return
    section("Enter readiness status")
    selected = st.selectbox("Communication record", communications, format_func=lambda row: f"{row.get('communication_id')} · {row.get('hospital_id')} · {row.get('readiness_status', 'Unknown')}")
    current = selected.get("readiness_status", "Unknown")
    statuses = ["Unknown", "Confirmed", "Not confirmed"]
    index = statuses.index(current) if current in statuses else 0
    new_status = st.selectbox("Dispatcher-entered readiness", statuses, index=index)
    st.caption("This update records a dispatcher-entered status; it does not establish that a hospital replied.")
    if st.button("Save readiness status", type="primary"):
        try:
            client.patch(f"/api/communications/{client.segment(str(selected.get('communication_id')))}", {"readiness_status": new_status}, protected=True)
            st.success("Readiness status saved on the prototype communication record.")
            st.rerun()
        except APIError as exc:
            show_api_error(str(exc), exc.status_code)
