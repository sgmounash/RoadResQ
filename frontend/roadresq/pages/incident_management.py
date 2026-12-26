from __future__ import annotations

import streamlit as st

from roadresq.api_client import APIError, RoadResQClient
from roadresq.pages.common import data, incident_options
from roadresq.ui import alert, page_header, section, show_api_error, status_pill


def render(client: RoadResQClient) -> None:
    page_header("Incident management", "Review submitted information, maintain dispatcher follow-up and update supported incident states.")
    if not client.dispatcher_configured:
        alert("Dispatcher access is required to view incident records.")
        return
    try:
        incidents = incident_options(client)
    except APIError as exc:
        show_api_error(str(exc), exc.status_code)
        return
    section("Incident queue")
    st.caption("The API returns the latest 100 records on this page; it does not expose a total count or filtering endpoint.")
    if not incidents:
        st.info("No incident records were returned by the backend.")
        return
    st.dataframe([{
        "Incident ID": row.get("incident_id", "Unknown"),
        "Status": row.get("incident_status", "Unknown"),
        "Submitted": row.get("submitted_at") or "Unknown",
    } for row in incidents], use_container_width=True, hide_index=True)
    ids = [str(row["incident_id"]) for row in incidents if row.get("incident_id")]
    chosen = st.selectbox("Open incident", ids, format_func=lambda value: f"{value} · {next((r.get('incident_status','Unknown') for r in incidents if r.get('incident_id') == value), 'Unknown')}")
    if st.button("Refresh selected incident", key="incident_refresh"):
        st.rerun()
    try:
        detail = data(client.get(f"/api/incidents/{client.segment(chosen)}", protected=True))
    except APIError as exc:
        show_api_error(str(exc), exc.status_code)
        return
    if not isinstance(detail, dict):
        st.error("The API returned an unexpected incident detail structure.")
        return
    section("Incident record")
    col1, col2, col3 = st.columns(3)
    col1.markdown(f"**Incident**  \n{detail.get('incident_id', 'Unknown')}")
    col2.markdown(f"**Status**  \n{status_pill(detail.get('incident_status'))}", unsafe_allow_html=True)
    col3.markdown(f"**Record type**  \n{detail.get('data_type', 'Unknown')}")
    follow_up = detail.get("dispatcher_follow_up") or {}
    verification = detail.get("verification") or {}
    assessment = detail.get("assessment") or {"status": "not_configured"}
    with st.expander("Reporter contact (dispatcher only)"):
        contact = detail.get("reporter_contact") or {}
        st.write(f"Name: {contact.get('name') or 'Unknown'}")
        st.write(f"Phone: {contact.get('phone_number') or 'Unknown'}")
    with st.expander("Dispatcher follow-up and verification", expanded=True):
        st.json({"dispatcher_follow_up": follow_up, "verification": verification}, expanded=True)
        if verification.get("required"):
            alert("Dispatcher verification is required for this incident.")
        if chosen in set(st.session_state.get("rr_local_location_pending", [])):
            alert("This incident was submitted without coordinates in the current Streamlit session. The API has no location-correction endpoint, so this frontend cannot persist a corrected location.")
    with st.expander("Assessment status"):
        st.write(f"Status: {assessment.get('status', 'not_configured')}")
        st.caption("No automated clinical assessment or severity score is implemented by the backend.")
        if assessment.get("history"):
            st.json(assessment.get("history"))
    section("Update dispatcher record")
    current_status = detail.get("incident_status", "Reported")
    valid_statuses = ["Reported", "In progress", "Closed", "Cancelled"]
    with st.form(f"incident_update_{chosen}"):
        new_status = st.selectbox("Incident status", valid_statuses, index=valid_statuses.index(current_status) if current_status in valid_statuses else 0)
        st.caption("The backend accepts these statuses but currently does not enforce transition order.")
        st.markdown("**Dispatcher follow-up**")
        defaults = ["Yes", "No", "Unknown"]
        update_followup = st.checkbox("Update follow-up fields")
        f1, f2 = st.columns(2)
        visible = f1.selectbox("Visible bleeding", defaults, index=defaults.index(follow_up.get("visible_bleeding", "Unknown")) if follow_up.get("visible_bleeding") in defaults else 2)
        severe = f2.selectbox("Severe bleeding", defaults, index=defaults.index(follow_up.get("severe_bleeding", "Unknown")) if follow_up.get("severe_bleeding") in defaults else 2)
        trapped = f1.selectbox("Trapped victims", defaults, index=defaults.index(follow_up.get("trapped_victims", "Unknown")) if follow_up.get("trapped_victims") in defaults else 2)
        fire_smoke = f2.selectbox("Fire or smoke", defaults, index=defaults.index(follow_up.get("fire_smoke", "Unknown")) if follow_up.get("fire_smoke") in defaults else 2)
        notes = st.text_area("Dispatcher notes", value=follow_up.get("notes", "") or "", max_chars=2000)
        update_verification = st.checkbox("Update verification requirement")
        verification_required = st.checkbox("Verification required", value=bool(verification.get("required", False)), disabled=not update_verification)
        submitted = st.form_submit_button("Save incident update", type="primary")
    if submitted:
        payload = {}
        if new_status != current_status:
            payload["incident_status"] = new_status
        if update_followup:
            payload["dispatcher_follow_up"] = {
                "visible_bleeding": visible,
                "severe_bleeding": severe,
                "trapped_victims": trapped,
                "fire_smoke": fire_smoke,
                "notes": notes,
            }
        if update_verification:
            payload["verification"] = {"required": verification_required}
        if not payload:
            st.info("No changes selected.")
        else:
            try:
                client.patch(f"/api/incidents/{client.segment(chosen)}", payload, protected=True)
                st.success("SIMULATED incident update saved in this session." if getattr(client, "is_demo_mode", False) else "Incident update saved.")
                st.rerun()
            except APIError as exc:
                show_api_error(str(exc), exc.status_code)
