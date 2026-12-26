from __future__ import annotations

from datetime import date, time

import streamlit as st

from roadresq.api_client import APIError, RoadResQClient
from roadresq.pages.common import data, optional_text
from roadresq.ui import alert, page_header, section, show_api_error

ACCIDENT_TYPES = [
    "Unknown",
    "Two-wheeler collision",
    "Car collision",
    "Multi-vehicle collision",
    "Pedestrian accident",
    "Vehicle rollover",
    "Other",
]


def render(client: RoadResQClient) -> None:
    page_header("Report an incident", "Capture reporter-provided information. Unknown details can remain unknown.", "PUBLIC REPORTING")
    alert("If this is an emergency, call 112 immediately. Do not wait for RoadResQ. This prototype is not connected to emergency services.", "danger")
    with st.form("incident_report_form", clear_on_submit=False):
        section("Incident details")
        col_a, col_b = st.columns(2)
        with col_a:
            accident_type = st.selectbox("Accident type", ACCIDENT_TYPES)
            other_description = st.text_input("Short description for Other", disabled=accident_type != "Other", max_chars=250)
            count_known = st.checkbox("Victim count is known")
            victim_count = st.number_input("Victim count", min_value=1, step=1, value=1, disabled=not count_known)
            if count_known:
                describe_victims = st.checkbox("Add individual consciousness entries", value=False)
                victim_entries = st.number_input("Number of victim entries", min_value=0, max_value=int(victim_count), value=0, disabled=not describe_victims)
            else:
                describe_victims = False
                victim_entries = 0
        with col_b:
            additional_information = st.text_area("Additional reporter information", height=130, max_chars=3000)
            include_datetime = st.checkbox("Provide accident date and time")
            if include_datetime:
                accident_date = st.date_input("Accident date", value=date.today())
                accident_time = st.time_input("Accident time", value=time(12, 0))
            else:
                accident_date = None
                accident_time = None

        if describe_victims and int(victim_entries) > 0:
            section("Reported victim observations")
            victims = []
            for index in range(int(victim_entries)):
                with st.expander(f"Victim entry {index + 1}", expanded=index < 2):
                    consciousness = st.selectbox("Consciousness", ["Unknown", "Conscious", "Unconscious"], key=f"victim_consciousness_{index}")
                    victim_ref = st.text_input("Optional reference", key=f"victim_ref_{index}", max_chars=80)
                    victims.append({"consciousness": consciousness, **({"victim_ref": victim_ref.strip()} if victim_ref.strip() else {})})
        else:
            victims = []

        section("Location information")
        has_coordinates = st.checkbox("Coordinates are available")
        if has_coordinates:
            loc_a, loc_b = st.columns(2)
            latitude_text = loc_a.text_input("Latitude", placeholder="-90 to 90")
            longitude_text = loc_b.text_input("Longitude", placeholder="-180 to 180")
        else:
            latitude_text = longitude_text = ""
        loc_a, loc_b = st.columns(2)
        landmark = loc_a.text_input("Nearby landmark", max_chars=250)
        location_status = loc_b.selectbox("Reporter location status", ["provided", "uncertain", "missing"], index=0 if has_coordinates else 2)
        manual_correction = st.text_input("Manual location correction", max_chars=250)

        section("Reporter contact")
        contact_a, contact_b = st.columns(2)
        phone_number = contact_a.text_input("Phone number (required)", max_chars=25, placeholder="Enter the reporter contact number")
        reporter_name = contact_b.text_input("Reporter name (optional)", max_chars=120)

        with st.expander("Attachment metadata (optional; no file upload)"):
            alert("This form can record metadata only. It does not upload or store a photo or video.", "info")
            attachment_name = st.text_input("File name")
            attachment_type = st.text_input("File type / MIME type", placeholder="image/jpeg")
            attachment_size = st.number_input("File size in bytes", min_value=0, step=1, value=0)
            attachment_reference = st.text_input("Existing storage reference (optional)")

        submitted = st.form_submit_button("Submit incident report", type="primary", use_container_width=True)

    if submitted:
        if not 5 <= len(phone_number.strip()) <= 25:
            st.error("Reporter phone number must contain between 5 and 25 characters.")
            return
        latitude = longitude = None
        if has_coordinates:
            try:
                latitude, longitude = float(latitude_text), float(longitude_text)
                if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
                    raise ValueError
            except ValueError:
                st.error("Enter a valid latitude and longitude within their allowed ranges.")
                return
        location = {
            "latitude": latitude,
            "longitude": longitude,
            "location_status": location_status,
            **({"landmark": landmark.strip()} if landmark.strip() else {}),
            **({"manual_correction": manual_correction.strip()} if manual_correction.strip() else {}),
        }
        payload = {
            "location": location,
            "accident_type": accident_type,
            "victims_count": int(victim_count) if count_known else None,
            "victims": victims,
            "reporter_contact": {"phone_number": phone_number.strip()},
        }
        if other_description.strip():
            payload["other_accident_description"] = other_description.strip()
        if optional_text(additional_information):
            payload["additional_information"] = additional_information.strip()
        if reporter_name.strip():
            payload["reporter_contact"]["name"] = reporter_name.strip()
        if include_datetime:
            payload["accident_datetime"] = {
                "reported_date": accident_date.isoformat(),
                "reported_time": accident_time.strftime("%H:%M:%S"),
                "timezone": "Asia/Kolkata",
            }
        if attachment_name.strip() or attachment_type.strip() or attachment_size:
            if not attachment_name.strip() or not attachment_type.strip() or not attachment_size:
                st.error("Attachment metadata requires a file name, file type and positive file size.")
                return
            attachment = {"file_name": attachment_name.strip(), "file_type": attachment_type.strip(), "file_size": int(attachment_size)}
            if attachment_reference.strip():
                attachment["storage_reference"] = attachment_reference.strip()
            payload["attachments"] = [attachment]
        try:
            response = client.post("/api/incidents", payload)
            result = data(response)
            if getattr(client, "is_demo_mode", False):
                st.success("SAMPLE incident added to this Streamlit session. No backend request was made.")
            else:
                st.success("Incident report received by the backend.")
            st.code(str(result.get("incident_id", "Incident ID unavailable")), language=None)
            st.write(f"Status: {result.get('incident_status', 'Unknown')}")
            instruction = result.get("emergency_instruction")
            if instruction:
                alert(instruction, "danger")
            if not has_coordinates or location_status in ("missing", "uncertain"):
                alert("Location verification is required before hospital recommendations can be calculated.")
                pending_ids = set(st.session_state.get("rr_local_location_pending", []))
                pending_ids.add(str(result.get("incident_id", "")))
                pending_ids.discard("")
                st.session_state["rr_local_location_pending"] = sorted(pending_ids)
        except APIError as exc:
            show_api_error(str(exc), exc.status_code)
