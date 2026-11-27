"""Page 5 — Contribution & feedback."""

import streamlit as st
from shared.utils import init_page, nav_button, page_banner, render_footer

init_page()

page_banner(
    "About this portal",
    "Built as a civic e-waste pickup service for municipal use, authorised dealers, and citizens.",
)

st.markdown("### What this portal includes")
c1, c2 = st.columns(2)
with c1:
    st.markdown(
        """
        - YOLOv8 image classification (Usable / Better / Trash)
        - Resident / Office posts + Scrap Dealer pickups
        - Live Leaflet map (heatmap, clusters, GPS pin)
        - OSRM road routes and Turf.js radius totals
        - E-waste awareness content
        """
    )
with c2:
    st.markdown(
        """
        | Component | Technology |
        |-----------|------------|
        | UI | Streamlit |
        | ML | Ultralytics YOLOv8 |
        | Map | Leaflet.js + OSM tiles |
        | Hotspots | Leaflet.heat |
        | Counts | Leaflet.markercluster |
        | Radius math | Turf.js |
        | Navigation | OSRM |
        | Geo search | Nominatim / Overpass |
        """
    )

st.markdown("### Send feedback")
with st.form("feedback_form", clear_on_submit=True):
    fb_name = st.text_input("Your name (optional)")
    fb_email = st.text_input("Email (optional)")
    fb_msg = st.text_area("Message", placeholder="Suggestions, bugs, or cities to add…", height=120)
    submitted = st.form_submit_button("Submit feedback", type="primary", use_container_width=True)

if submitted:
    if not fb_msg.strip():
        st.warning("Please write a message before submitting.")
    else:
        st.session_state.feedbacks.append({
            "name": fb_name or "Anonymous",
            "email": fb_email or "—",
            "message": fb_msg.strip(),
        })
        st.success("Thank you! Your feedback was recorded.")

if st.session_state.feedbacks:
    st.markdown("#### Recent feedback (this session)")
    for i, fb in enumerate(reversed(st.session_state.feedbacks[-5:]), 1):
        st.markdown(
            f"**{i}. {fb['name']}** ({fb['email']})  \n{fb['message']}"
        )

st.markdown("### How you can help")
st.markdown(
    """
    - Direct households and offices to authorised collectors listed on the map  
    - Use the photo check before dumping devices with mixed waste  
    - Add missing recycling centres on [OpenStreetMap](https://www.openstreetmap.org) so the register stays current  
    """
)

st.markdown("### Project details")
st.text_input("Institution", value="Your College Name", key="inst")
st.text_input("Team members", value="Name 1, Name 2", key="team")
st.text_input("Project guide", value="Guide Name", key="guide")
st.text_input("Contact email", value="your.email@college.edu", key="email")

st.divider()
nav_button("Back to Home", "Home", key="contrib_home")
render_footer()
