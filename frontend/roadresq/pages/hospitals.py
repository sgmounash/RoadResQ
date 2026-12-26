from __future__ import annotations

import pandas as pd
import streamlit as st

from roadresq.api_client import APIError, RoadResQClient
from roadresq.pages.common import data, incident_options
from roadresq.ui import alert, display_value, page_header, section, show_api_error


def _capability(value):
    return "Unknown" if value is None else ("Yes" if value else "No")


def render(client: RoadResQClient) -> None:
    page_header("Hospital directory", "Browse recorded facility information and request the backend’s distance-ranked shortlist.")
    tab_directory, tab_recommendations = st.tabs(["Directory & nearby", "Incident recommendations"])
    with tab_directory:
        section("Hospital records")
        try:
            payload = client.get("/api/hospitals", protected=False, params={"skip": 0, "limit": 100})
            hospitals = data(payload)
            hospitals = hospitals if isinstance(hospitals, list) else []
        except APIError as exc:
            show_api_error(str(exc), exc.status_code)
            hospitals = []
        if hospitals:
            st.dataframe([{
                "Hospital": row.get("hospital_name", "Unknown"),
                "ID": row.get("hospital_id", "Unknown"),
                "Emergency department": _capability(row.get("emergency_department")),
                "Trauma care": _capability(row.get("trauma_care")),
                "ICU": _capability(row.get("icu_available")),
                "Data type": row.get("data_type", "Unknown"),
                "Source": row.get("source", "Unknown"),
            } for row in hospitals], use_container_width=True, hide_index=True)
            with st.expander("Hospital details"):
                chosen_summary = st.selectbox("Select hospital", hospitals, format_func=lambda row: f"{row.get('hospital_name', 'Unknown')} · {row.get('hospital_id', '')}", key="hospital_details_select")
                chosen = chosen_summary
                try:
                    details_response = data(client.get(f"/api/hospitals/{client.segment(str(chosen_summary.get('hospital_id', '')))}", protected=False))
                    if isinstance(details_response, dict):
                        chosen = details_response
                except APIError as exc:
                    show_api_error(str(exc), exc.status_code)
                st.markdown(f"### {chosen.get('hospital_name', 'Unknown')}")
                columns = st.columns(3)
                columns[0].write(f"Emergency department: {_capability(chosen.get('emergency_department'))}")
                columns[1].write(f"Trauma care: {_capability(chosen.get('trauma_care'))}")
                columns[2].write(f"ICU: {_capability(chosen.get('icu_available'))}")
                st.write(f"Facility type: {display_value(chosen.get('facility_type'))}")
                st.write(f"Operating hours: {display_value(chosen.get('operating_hours'))}")
                st.write(f"Capability data type: {display_value(chosen.get('capability_data_type'))}")
                st.write(f"Verified on: {display_value(chosen.get('verified_on'))}")
                st.write(f"Source: {display_value(chosen.get('source_url') or chosen.get('source'))}")
                if chosen.get("is_simulated"):
                    alert("This hospital record is labelled simulated by the backend.", "warning")
            points = [{"latitude": row["latitude"], "longitude": row["longitude"]} for row in hospitals if row.get("latitude") is not None and row.get("longitude") is not None]
            if points:
                section("Recorded hospital locations")
                st.caption("SAMPLE fixture coordinates; not live hospital locations." if getattr(client, "is_demo_mode", False) else "Only backend-provided coordinates are shown. This is not road routing or an ETA.")
                st.map(pd.DataFrame(points), latitude="latitude", longitude="longitude")
        else:
            st.caption("No hospital records were returned.")
        section("Nearby facilities")
        with st.form("nearby_hospitals_form"):
            a, b, c = st.columns(3)
            near_lat_text = a.text_input("Latitude", key="nearby_lat", placeholder="Required")
            near_lon_text = b.text_input("Longitude", key="nearby_lon", placeholder="Required")
            radius = c.number_input("Radius (km)", min_value=0.1, max_value=500.0, value=25.0, step=1.0)
            run_nearby = st.form_submit_button("Find nearby records")
        if run_nearby:
            try:
                near_lat = float(near_lat_text)
                near_lon = float(near_lon_text)
                if not -90 <= near_lat <= 90 or not -180 <= near_lon <= 180:
                    raise ValueError
            except ValueError:
                st.error("Enter both coordinates to run the nearby search.")
                return
            try:
                nearby = data(client.get("/api/hospitals/nearby", protected=False, params={"latitude": near_lat, "longitude": near_lon, "radius_km": radius, "limit": 100}))
                rows = nearby if isinstance(nearby, list) else []
                st.dataframe([{"Hospital": row.get("hospital_name", "Unknown"), "Distance (straight line km)": row.get("distance_km"), "Emergency": _capability(row.get("emergency_department")), "Trauma": _capability(row.get("trauma_care")), "ICU": _capability(row.get("icu_available"))} for row in rows], use_container_width=True, hide_index=True)
                alert("SAMPLE / SIMULATED nearby results. Straight-line distances are not clinical recommendations or confirmation of availability." if getattr(client, "is_demo_mode", False) else "Nearby lookup is a straight-line distance filter, not a clinical recommendation or confirmation of availability.", "info")
            except APIError as exc:
                show_api_error(str(exc), exc.status_code)

    with tab_recommendations:
        section("Recommendation request")
        if not client.dispatcher_configured:
            alert("Dispatcher API key required for incident recommendations.")
            return
        try:
            incidents = incident_options(client)
        except APIError as exc:
            show_api_error(str(exc), exc.status_code)
            return
        if not incidents:
            st.caption("No incidents are available for recommendation lookup.")
            return
        selected = st.selectbox("Incident", incidents, format_func=lambda row: f"{row.get('incident_id')} · {row.get('incident_status', 'Unknown')}", key="recommendation_incident")
        radius = st.number_input("Search radius (km)", min_value=0.1, max_value=500.0, value=50.0, step=1.0, key="recommendation_radius")
        if st.button("Load hospital shortlist", type="primary"):
            incident_id = selected.get("incident_id")
            try:
                response = data(client.get(f"/api/incidents/{client.segment(str(incident_id))}/recommendations", protected=True, params={"radius_km": radius, "limit": 100}))
                if not isinstance(response, dict):
                    st.error("Unexpected recommendation response.")
                elif response.get("recommendation_status") == "location_missing":
                    alert(response.get("message", "Verify incident location before ranking hospitals."))
                else:
                    alert(response.get("message", "Verify capabilities and availability with the hospital."), "info")
                    rows = response.get("results", [])
                    if rows:
                        st.dataframe([{
                            "Hospital": row.get("hospital_name", "Unknown"),
                            "Distance km (straight line)": row.get("distance_km"),
                            "Emergency department": _capability((row.get("capabilities") or {}).get("emergency_department")),
                            "Trauma care": _capability((row.get("capabilities") or {}).get("trauma_care")),
                            "ICU": _capability((row.get("capabilities") or {}).get("icu_available")),
                            "Availability": row.get("availability", "Unknown"),
                            "Readiness": row.get("readiness", "Unknown"),
                            "Data type": row.get("data_type", "Unknown"),
                        } for row in rows], use_container_width=True, hide_index=True)
                    else:
                        st.caption("No hospital records within the requested radius were returned.")
                    st.caption("Ranking is by Haversine straight-line distance only. Hospital capabilities and availability require dispatcher confirmation.")
            except APIError as exc:
                show_api_error(str(exc), exc.status_code)
