"""Page 4 — E-waste awareness."""

import streamlit as st
from shared.utils import init_page, nav_button, page_banner, render_footer

init_page()

page_banner(
    "Help & awareness",
    "Why e-waste should go to authorised collectors — not to the roadside or a burning dump.",
)

st.markdown("### Why this portal exists")
p1, p2 = st.columns(2)
with p1:
    st.markdown(
        """<div class="info-card"><h3>Growing global waste</h3>
        <p>Millions of tonnes of e-waste are produced yearly. Devices are discarded faster than they are recycled.</p></div>""",
        unsafe_allow_html=True,
    )
    st.markdown(
        """<div class="info-card" style="margin-top:12px"><h3>Toxic materials</h3>
        <p>Lead, mercury, and cadmium in electronics pollute soil and water when dumped improperly.</p></div>""",
        unsafe_allow_html=True,
    )
with p2:
    st.markdown(
        """<div class="info-card"><h3>Health impact</h3>
        <p>Informal recycling exposes workers to harmful chemicals. Certified centers are safer.</p></div>""",
        unsafe_allow_html=True,
    )
    st.markdown(
        """<div class="info-card" style="margin-top:12px"><h3>Lost resources</h3>
        <p>Gold, copper, and rare metals are wasted when devices are not recovered.</p></div>""",
        unsafe_allow_html=True,
    )

st.markdown("### What you can do here")
a, b, c = st.columns(3)
with a:
    st.markdown('<div class="info-card"><h3>Check a photo</h3><p>Usable, repairable, or recycle only.</p></div>', unsafe_allow_html=True)
    nav_button("Check a device", "ML Classifier", key="about_ml")
with b:
    st.markdown('<div class="info-card"><h3>Post e-waste</h3><p>Tick items, add weight, pin your home or shop.</p></div>', unsafe_allow_html=True)
    nav_button("Post e-waste", "Post E-Waste", key="about_post")
with c:
    st.markdown('<div class="info-card"><h3>Pickup map</h3><p>Scrap dealers reserve jobs and open directions.</p></div>', unsafe_allow_html=True)
    nav_button("Open pickup map", "Live Map", key="about_map")

st.info(
    "**Usable:** reuse or donate.  \n"
    "**Better:** repair or sell for parts.  \n"
    "**Trash:** publish a pickup or take it to a registered recycler."
)

render_footer()
