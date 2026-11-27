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
    "Sellers post e-waste with a map pin. Scrap dealers see density on the map, reserve a pickup, and navigate to it.",
)

user = st.session_state.get("user")
if user:
    st.info(f"Signed in as {user['name']} ({role_label(user['role'])}).")

stats = listing_stats()
waiting = stats.get("available") or {"n": 0, "kg": 0}
reserved = stats.get("reserved") or stats.get("claimed") or {"n": 0, "kg": 0}
collected = stats.get("collected") or {"n": 0, "kg": 0}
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
        f'<div class="stat-box"><div class="stat-num">{reserved["n"]}</div><div class="stat-lbl">Reserved by dealers</div></div>',
        unsafe_allow_html=True,
    )
with s4:
    st.markdown(
        f'<div class="stat-box"><div class="stat-num">{collected["n"]}</div><div class="stat-lbl">Collected</div></div>',
        unsafe_allow_html=True,
    )

st.markdown("### Select your role")
c1, c2 = st.columns(2)
with c1:
    st.markdown(
        """
        <div class="action-tile">
            <h3>Seller</h3>
            <p>Post e-waste from home or office: tick items, add weight, pin the location, optional photo.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if st.button("Post e-waste", key="home_seller", use_container_width=True):
        st.session_state["intended_role"] = "resident"
        go_to_page("Post E-Waste" if user and user.get("role") == "resident" else "Login")
with c2:
    st.markdown(
        """
        <div class="action-tile">
            <h3>Scrap Dealer</h3>
            <p>See clusters and heat on the map, reserve a pickup, then open turn-by-turn directions.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if st.button("Collect pickups", key="home_dealer", use_container_width=True):
        st.session_state["intended_role"] = "dealer"
        go_to_page("Live Map" if user and user.get("role") == "dealer" else "Login")

st.markdown(
    """
    <div class="section-panel">
        <h2 style="color:#1e3a5f;font-size:15px;margin:0 0 8px 0">How it works</h2>
        <ol style="color:#333;line-height:1.7;font-size:13px;padding-left:18px;margin:0">
            <li>Seller logs in, ticks items, enters weight, pins GPS / map location, and publishes as Available.</li>
            <li>Scrap dealer opens the density map, sees how many posts and kilograms wait in an area, then taps Accept Pickup (Available to Reserved).</li>
            <li>Get Directions opens turn-by-turn navigation. After collection the pin leaves the public map.</li>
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
