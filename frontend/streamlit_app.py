from __future__ import annotations

import streamlit as st

from roadresq.api_client import APIError
from roadresq.config import API_BASE_URL, DEMO_MODE
from roadresq.demo_client import make_client
from roadresq.demo_data import DEMO_NOTICE
from roadresq.pages import (
    ambulances,
    dashboard,
    handovers,
    hospitals,
    incident_management,
    readiness,
    report_incident,
    system_health,
    communications,
)
from roadresq.ui import inject_theme, sidebar_brand

st.set_page_config(
    page_title="RoadResQ | Emergency Coordination",
    page_icon="assets/roadresq_logo.svg",
    layout="wide",
    initial_sidebar_state="expanded",
)
inject_theme()
client = make_client(DEMO_MODE, st.session_state)

PAGES = {
    "Dispatcher Dashboard": ("⌂", dashboard.render),
    "Report Incident": ("＋", report_incident.render),
    "Incident Management": ("◈", incident_management.render),
    "Hospitals & Recommendations": ("✚", hospitals.render),
    "Ambulance Management": ("▰", ambulances.render),
    "Emergency Communications": ("◉", communications.render),
    "Hospital Readiness": ("✓", readiness.render),
    "Hospital Handover": ("⇢", handovers.render),
    "System Health": ("⌁", system_health.render),
}

sidebar_brand()
st.sidebar.markdown('<div class="rr-eyebrow">WORKSPACE</div>', unsafe_allow_html=True)
selected = st.sidebar.radio(
    "Navigation",
    list(PAGES),
    format_func=lambda label: f"{PAGES[label][0]}   {label}",
    label_visibility="collapsed",
    key="rr_navigation",
)
st.sidebar.markdown("<hr>", unsafe_allow_html=True)
if DEMO_MODE:
    st.sidebar.caption("OFFLINE DEMONSTRATION")
    st.sidebar.markdown("🟡 **DEMO MODE active**")
    st.sidebar.caption("Backend not contacted · sample data only")
else:
    st.sidebar.caption("BACKEND CONNECTION")
    with st.spinner("Checking backend connection..."):
        try:
            health = client.get("/health")
            st.sidebar.markdown("🟢 **API reachable**")
            st.sidebar.caption(f"{API_BASE_URL} · {health.get('service', 'RoadResQ API')}")
        except APIError:
            st.sidebar.markdown("🔴 **API unavailable**")
            st.sidebar.caption(API_BASE_URL)

if DEMO_MODE:
    st.sidebar.markdown("🟡 Dispatcher UI enabled for local demo")
elif client.dispatcher_configured:
    st.sidebar.markdown("🔐 Dispatcher access configured")
else:
    st.sidebar.markdown("🟡 Dispatcher access not configured")
    st.sidebar.caption("Set ROADRESQ_DISPATCHER_API_KEY in frontend/.env or Streamlit secrets.")
st.sidebar.markdown('<div class="rr-footer">RoadResQ prototype · Dispatcher support only</div>', unsafe_allow_html=True)

if DEMO_MODE:
    st.markdown(
        f'<div class="rr-alert rr-info"><strong>DEMO MODE · SAMPLE / SIMULATED ONLY</strong><br>{DEMO_NOTICE}<br>Changes stay in this browser session and are not sent to the backend.</div>',
        unsafe_allow_html=True,
    )

try:
    with st.spinner("Loading RoadResQ records..."):
        PAGES[selected][1](client)
except APIError as exc:
    from roadresq.ui import page_header, show_api_error

    page_header(selected, "The requested operation could not be completed.")
    show_api_error(str(exc), exc.status_code)
