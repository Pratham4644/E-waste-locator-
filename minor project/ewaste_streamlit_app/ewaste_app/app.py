"""
Home — Municipal E-Waste Collection Portal
"""

import streamlit as st

from shared.utils import DEVICES, go_to_page, init_page, nav_button, page_banner, render_footer, role_label

st.set_page_config(
    page_title="E-Waste Collection Portal",
    page_icon="shared/portal_mark.png",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_page()
from shared.db import listing_stats

page_banner(
    "Home",
    "Use this portal to request a pickup, collect e-waste in your area, or monitor city listings.",
)

user = st.session_state.get("user")
if user:
    st.info(f"Signed in as {user['name']} ({role_label(user['role'])}).")

stats = listing_stats()
waiting = stats["available"]
s1, s2, s3, s4 = st.columns(4)
with s1:
    st.markdown(
        f'<div class="stat-box"><div class="stat-num">{waiting["n"]}</div><div class="stat-lbl">Waiting for pickup</div></div>',
        unsafe_allow_html=True,
    )
with s2:
    st.markdown(
        f'<div class="stat-box"><div class="stat-num">{waiting["kg"]}</div><div class="stat-lbl">Kg available now</div></div>',
        unsafe_allow_html=True,
    )
with s3:
    st.markdown(
        f'<div class="stat-box"><div class="stat-num">{stats["claimed"]["n"]}</div><div class="stat-lbl">Claimed by dealers</div></div>',
        unsafe_allow_html=True,
    )
with s4:
    st.markdown(
        f'<div class="stat-box"><div class="stat-num">{stats["collected"]["n"]}</div><div class="stat-lbl">Collected</div></div>',
        unsafe_allow_html=True,
    )

st.markdown("### Select your role")
c1, c2, c3 = st.columns(3)
with c1:
    st.markdown(
        """
        <div class="action-tile">
            <h3>Citizen / Office</h3>
            <p>Request pickup of old phones, cables, TVs and batteries from a home or office.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if st.button("Give e-waste", key="home_citizen", use_container_width=True):
        st.session_state["intended_role"] = "resident"
        go_to_page("Post E-Waste" if user and user.get("role") == "resident" else "Login")
with c2:
    st.markdown(
        """
        <div class="action-tile">
            <h3>Authorised Dealer</h3>
            <p>Find nearby listings, claim a pickup, follow the driving route, and mark it collected.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if st.button("Collect pickups", key="home_dealer", use_container_width=True):
        st.session_state["intended_role"] = "dealer"
        go_to_page("Live Map" if user and user.get("role") == "dealer" else "Login")
with c3:
    st.markdown(
        """
        <div class="action-tile">
            <h3>Government Officer</h3>
            <p>View the city map and current pickup volumes. Officers monitor; dealers collect.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if st.button("Open city map", key="home_govt", use_container_width=True):
        st.session_state["intended_role"] = "government"
        go_to_page("Live Map")

st.markdown(
    """
    <div class="section-panel">
        <h2 style="color:#1e3a5f;font-size:15px;margin:0 0 8px 0">Procedure</h2>
        <ol style="color:#333;line-height:1.7;font-size:13px;padding-left:18px;margin:0">
            <li>Citizen / Office logs in, lists items and weight, pins the location, and publishes the request as Available.</li>
            <li>Dealer opens the city map, filters by distance or item type, claims the job, and follows the road route.</li>
            <li>After collection, the dealer marks Pickup done. Officers can view the same map for monitoring.</li>
        </ol>
    </div>
    """,
    unsafe_allow_html=True,
)

e1, e2 = st.columns(2)
with e1:
    st.markdown("To check device condition from a photograph:")
    nav_button("Check a device photo", "ML Classifier", key="home_ml")
with e2:
    st.markdown("New users may register. Demo password: demo123")
    nav_button("Login / Register", "Login", key="home_login")

st.markdown(
    "<p style='font-size:13px;color:#333'><strong>Accepted items:</strong> "
    + ", ".join(DEVICES)
    + "</p>",
    unsafe_allow_html=True,
)

render_footer()
