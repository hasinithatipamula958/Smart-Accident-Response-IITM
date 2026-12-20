import os
import pandas as pd
import pydeck as pdk
import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")

st.set_page_config(
    page_title="Hospital Response Dashboard",
    page_icon="🏥",
    layout="wide",
)

st.title("Hospital Response Dashboard")
st.caption("Smart Accident Response System — Prototype")

if st.button("Refresh dashboard"):
    st.rerun()

try:
    response = requests.get(f"{API_URL}/incidents", timeout=10)
    response.raise_for_status()
    incidents = response.json()
except requests.exceptions.RequestException as error:
    st.error(f"Could not connect to the backend: {error}")
    st.stop()

# -------------------- OVERVIEW --------------------
st.subheader("Incident overview")

total = len(incidents)
resolved = sum(i.get("status") == "RESOLVED" for i in incidents)
active = total - resolved
awaiting_hospital = sum(
    i.get("status") in {"HOSPITAL_NOTIFIED", "HOSPITAL_ACCEPTED"}
    for i in incidents
)

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total incidents", total)
col2.metric("Active incidents", active)
col3.metric("Awaiting hospital", awaiting_hospital)
col4.metric("Resolved incidents", resolved)

st.divider()

# -------------------- INCIDENT LIST --------------------
st.subheader("Incident list")

if not incidents:
    st.info("No incidents have been recorded yet.")
    st.stop()

table_rows = [
    {
        "Incident ID": incident.get("incident_id"),
        "Status": incident.get("status"),
        "Latitude": incident.get("latitude"),
        "Longitude": incident.get("longitude"),
        "Description": incident.get("description") or "—",
        "Created at": incident.get("created_at") or "—",
    }
    for incident in incidents
]

st.dataframe(pd.DataFrame(table_rows), use_container_width=True, hide_index=True)

# -------------------- INCIDENT DETAILS --------------------
st.divider()
st.subheader("Incident details")

incident_ids = [i["incident_id"] for i in incidents]
selected_id = st.selectbox(
    "Select an incident",
    incident_ids,
    format_func=lambda value: f"{value[:8]}…",
)

details = None
try:
    detail_response = requests.get(
        f"{API_URL}/incidents/{selected_id}/details",
        timeout=10,
    )
    detail_response.raise_for_status()
    details = detail_response.json()

    left, right = st.columns(2)
    with left:
        st.write("**Status:**", details.get("status", "—"))
        st.write("**Description:**", details.get("description") or "—")
        st.write("**Latitude:**", details.get("latitude", "—"))
        st.write("**Longitude:**", details.get("longitude", "—"))

    with right:
        st.write(
            "**Assigned hospital:**",
            details.get("assigned_hospital_id") or "Not assigned",
        )
        ambulance = details.get("ambulance")
        st.write(
            "**Assigned ambulance:**",
            ambulance.get("vehicle_number", "—") if ambulance else "Not assigned",
        )
        st.write("**Created at:**", details.get("created_at") or "—")

    latitude = details.get("latitude")
    longitude = details.get("longitude")
    if latitude is not None and longitude is not None:
        st.write("**Incident location**")
        st.map(pd.DataFrame([{"lat": latitude, "lon": longitude}]))
except requests.exceptions.RequestException as error:
    st.error(f"Could not load incident details: {error}")

# -------------------- HOSPITAL RESPONSES --------------------
st.divider()
st.subheader("Hospital responses")

try:
    hospital_response = requests.get(
        f"{API_URL}/incidents/{selected_id}/hospital-responses",
        timeout=10,
    )
    hospital_response.raise_for_status()
    hospital_responses = hospital_response.json()

    if not hospital_responses:
        st.info("No hospital notification records exist for this incident yet.")
        if st.button("Create hospital notification records"):
            try:
                notify_response = requests.post(
                    f"{API_URL}/incidents/{selected_id}/notify-hospitals",
                    timeout=10,
                )
                if notify_response.ok:
                    st.success(
                        "Notification records created. No real hospitals were contacted."
                    )
                    st.rerun()
                else:
                    st.error(
                        f"Backend returned {notify_response.status_code}: "
                        f"{notify_response.text}"
                    )
            except requests.exceptions.RequestException as error:
                st.error(f"Could not create notification records: {error}")
    else:
        hospital_info_by_id = {}
        if details and details.get("latitude") is not None and details.get("longitude") is not None:
            try:
                nearby_response = requests.get(
                    f"{API_URL}/hospitals/nearby",
                    params={
                        "latitude": details.get("latitude"),
                        "longitude": details.get("longitude"),
                        "radius": 5000,
                    },
                    timeout=10,
                )
                nearby_response.raise_for_status()
                for item in nearby_response.json():
                    hospital_info_by_id[item["hospital_id"]] = item
            except requests.exceptions.RequestException as error:
                st.warning(
                    "Hospital response statuses loaded, but location and "
                    f"distance details could not be loaded: {error}"
                )

        st.divider()
        st.subheader("Accident and nearby hospitals map")

        map_rows = []
        incident_lat = details.get("latitude") if details else None
        incident_lon = details.get("longitude") if details else None

        if incident_lat is not None and incident_lon is not None:
            map_rows.append(
                {
                    "latitude": incident_lat,
                    "longitude": incident_lon,
                    "color": "#E53935",
                    "name": "Accident Location",
                }
            )

        accepted_ids = {
            hospital["hospital_id"]
            for hospital in hospital_responses
            if hospital.get("response_status") == "ACCEPTED"
        }

        for hospital in hospital_responses:
            hospital_id = hospital["hospital_id"]
            info = hospital_info_by_id.get(hospital_id)
            if info:
                accepted = hospital_id in accepted_ids
                map_rows.append(
                    {
                        "latitude": info["latitude"],
                        "longitude": info["longitude"],
                        "color": "#16A34A" if accepted else "#2563EB",
                        "name": hospital["hospital_name"],
                    }
                )

        if map_rows and incident_lat is not None and incident_lon is not None:
            map_df = pd.DataFrame(map_rows)
            map_df["rgb"] = map_df["color"].apply(
                lambda c: [int(c[i : i + 2], 16) for i in (1, 3, 5)]
            )

            layer = pdk.Layer(
                "ScatterplotLayer",
                data=map_df,
                get_position="[longitude, latitude]",
                get_fill_color="rgb",
                get_radius=180,
                pickable=True,
            )
            view = pdk.ViewState(
                latitude=incident_lat,
                longitude=incident_lon,
                zoom=12,
                pitch=0,
            )
            st.pydeck_chart(
                pdk.Deck(
                    layers=[layer],
                    initial_view_state=view,
                    tooltip={"text": "{name}"},
                )
            )
            st.markdown(
                "**Map Legend**\n"
                "- 🔴 Accident location\n"
                "- 🟢 Hospital accepted\n"
                "- 🔵 Hospital pending/rejected"
            )
        else:
            st.info("No location data available for the map.")

        for hospital in hospital_responses:
            hospital_id = hospital["hospital_id"]
            info = hospital_info_by_id.get(hospital_id)

            with st.container(border=True):
                hospital_col, status_col = st.columns([3, 1])
                hospital_col.write(f"### {hospital['hospital_name']}")
                hospital_col.caption(f"Hospital ID: {hospital_id}")

                if info:
                    hospital_col.write(
                        f"**Location:** {info['latitude']}, {info['longitude']}"
                    )
                    hospital_col.write(
                        "**Availability:** Available (listed by nearby-hospitals API)"
                    )
                    distance = info.get("distance_metres")
                    if distance is not None:
                        distance_text = (
                            f"{distance / 1000:.2f} km"
                            if distance >= 1000
                            else f"{distance:.0f} m"
                        )
                        hospital_col.write(
                            f"**Distance from incident:** {distance_text}"
                        )
                else:
                    hospital_col.write("**Location:** Not available from API")
                    hospital_col.write(
                        "**Availability:** Not currently listed as available within 5 km"
                    )
                    hospital_col.write("**Distance from incident:** Not available")

                status_col.write("**Response status**")
                status_col.write(f"**{hospital['response_status']}**")

                if hospital["response_status"] == "PENDING":
                    accept_col, reject_col = st.columns(2)
                    if accept_col.button(
                        "Accept incident",
                        key=f"accept_{hospital['response_id']}",
                    ):
                        try:
                            result = requests.patch(
                                f"{API_URL}/incidents/{selected_id}/hospitals/{hospital_id}/respond",
                                params={"response_status": "ACCEPTED"},
                                timeout=10,
                            )
                            if result.ok:
                                st.success("Hospital acceptance recorded.")
                                st.rerun()
                            else:
                                st.error(
                                    f"Backend returned {result.status_code}: {result.text}"
                                )
                        except requests.exceptions.RequestException as error:
                            st.error(f"Could not submit acceptance: {error}")

                    if reject_col.button(
                        "Reject incident",
                        key=f"reject_{hospital['response_id']}",
                    ):
                        try:
                            result = requests.patch(
                                f"{API_URL}/incidents/{selected_id}/hospitals/{hospital_id}/respond",
                                params={"response_status": "REJECTED"},
                                timeout=10,
                            )
                            if result.ok:
                                st.success("Hospital rejection recorded.")
                                st.rerun()
                            else:
                                st.error(
                                    f"Backend returned {result.status_code}: {result.text}"
                                )
                        except requests.exceptions.RequestException as error:
                            st.error(f"Could not submit rejection: {error}")
except requests.exceptions.RequestException as error:
    st.error(f"Could not load hospital responses: {error}")

st.caption(
    "Prototype notice: hospital notifications and responses are database simulations. "
    "This dashboard does not contact real hospitals or dispatch real ambulances. "
    "Availability is based on the prototype database."
)
