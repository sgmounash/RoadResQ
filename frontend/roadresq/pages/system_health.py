from __future__ import annotations

from datetime import datetime, timezone

import streamlit as st

from roadresq.api_client import APIError, RoadResQClient
from roadresq.ui import alert, page_header, section, show_api_error


def render(client: RoadResQClient) -> None:
    page_header("System health", "Inspect the public health response and dispatcher authentication path.", "PLATFORM STATUS")
    section("API health endpoint")
    is_demo = getattr(client, "is_demo_mode", False)
    if is_demo:
        alert("DEMO MODE: no backend request was made. API and MongoDB health are unknown.", "info")
    else:
        try:
            health = client.get("/health")
            st.success(f"Health endpoint responded · {health.get('status', 'Unknown')}")
            st.write(f"Service: {health.get('service', 'Unknown')}")
            st.caption("The backend health handler returns a status response; it does not independently verify MongoDB with a ping.")
        except APIError as exc:
            show_api_error(str(exc), exc.status_code)
    section("Dispatcher API access")
    if is_demo:
        st.caption("Dispatcher pages are unlocked for the local demo only. No API key was used.")
    elif not client.dispatcher_configured:
        alert("No dispatcher key is configured in this frontend process. Protected API calls are disabled.")
    else:
        try:
            client.get("/api/incidents", protected=True, params={"skip": 0, "limit": 1})
            st.success("Authenticated dispatcher request succeeded.")
        except APIError as exc:
            show_api_error(str(exc), exc.status_code)
    section("Prototype capability boundaries")
    st.dataframe([
        {"Area": "Incident assessment", "Current status": "Not configured; no automated diagnosis or severity score"},
        {"Area": "Emergency services", "Current status": "No 112/108 integration"},
        {"Area": "Communications", "Current status": "Simulated records only; no SMS or calls sent"},
        {"Area": "Ambulances", "Current status": "Status records only; no live GPS tracking"},
        {"Area": "Hospitals", "Current status": "Recorded capabilities; availability/readiness may be Unknown"},
        {"Area": "Travel information", "Current status": "No road routing, traffic ETA or live route"},
    ], use_container_width=True, hide_index=True)
    st.caption(f"Last checked in this page view: {datetime.now(timezone.utc).isoformat(timespec='seconds')}")
