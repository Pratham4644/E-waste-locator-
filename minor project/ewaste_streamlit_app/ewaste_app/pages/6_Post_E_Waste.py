"""Seller — create an e-waste pickup post with checklist, weight, photo, and map pin."""

import streamlit as st

from shared.db import CHECKLIST_ITEMS, create_listing, resident_listings
from shared.map_component import consume_map_event, render_ewaste_map
from shared.utils import APP_DIR, geocode_location, init_page, nav_button, page_banner, render_footer

init_page()

page_banner(
    "Post e-waste",
    "Tick what you have, enter estimated weight, pin your house or shop, then publish as Available.",
)

user = st.session_state.get("user")
if not user:
    st.warning("Please login as a **Seller** to post e-waste for pickup.")
    nav_button("Go to Login", "Login", key="post_need_login")
    render_footer()
    st.stop()

if user["role"] != "resident":
    st.info("Scrap dealers use the **pickup map**. Only sellers create pickup posts.")
    nav_button("Open pickup map", "Live Map", key="dealer_to_map")
    render_footer()
    st.stop()

st.markdown('<p><span class="step-num">1</span> <strong>What are you giving?</strong></p>', unsafe_allow_html=True)
picked = st.multiselect(
    "Item checklist",
    CHECKLIST_ITEMS,
    default=st.session_state.get("post_checklist") or ["Mobiles"],
)
st.session_state["post_checklist"] = picked
custom = st.text_input(
    "Other / custom items (optional)",
    value=st.session_state.get("post_custom", ""),
    placeholder="e.g. 2 printers, mixed chargers",
)
st.session_state["post_custom"] = custom
weight = st.number_input(
    "Estimated total weight (kg)",
    min_value=0.1,
    max_value=2000.0,
    value=float(st.session_state.get("post_weight") or 2.0),
    step=0.5,
)
st.session_state["post_weight"] = weight
photo = st.file_uploader(
    "Optional photo",
    type=["jpg", "jpeg", "png", "webp"],
    help="A phone picture of the pile helps the dealer.",
)

st.markdown('<p><span class="step-num">2</span> <strong>Pin the pickup location</strong></p>', unsafe_allow_html=True)
addr_col, geo_col = st.columns([2, 1])
with addr_col:
    address = st.text_input(
        "Address / landmark",
        value=st.session_state.get("post_address", "Pune, Maharashtra"),
        placeholder="Building, street, area",
    )
    st.session_state["post_address"] = address
with geo_col:
    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("Show address on map", use_container_width=True):
        geo = geocode_location(address)
        if geo:
            st.session_state.pin_lat = geo["lat"]
            st.session_state.pin_lon = geo["lon"]
            st.success(geo["address"])
        else:
            st.error("Could not find that address. Use GPS or drag the pin.")

st.caption("Tap **Use my GPS** on the map, or drag the pin onto your gate / shop. Latitude and longitude are saved with the post.")
event = render_ewaste_map(
    listings=[],
    mode="pin",
    center=[st.session_state.pin_lat, st.session_state.pin_lon],
    pin=[st.session_state.pin_lat, st.session_state.pin_lon],
    zoom=16,
    show_heat=False,
    show_clusters=False,
    key="pin_map",
)
evt = consume_map_event(event, "_pin_event_id")
if evt:
    if evt.get("action") in ("pin", "gps") and evt.get("lat") is not None:
        st.session_state.pin_lat = float(evt["lat"])
        st.session_state.pin_lon = float(evt["lon"])
        if evt.get("action") == "gps":
            st.success("GPS location captured.")
        st.rerun()
    elif evt.get("action") == "gps_error":
        st.warning(evt.get("message") or "GPS failed. Allow location access or drag the pin.")

st.caption(
    f"Saved coordinates: **{st.session_state.pin_lat:.6f}, {st.session_state.pin_lon:.6f}**"
)

st.markdown('<p><span class="step-num">3</span> <strong>Publish</strong></p>', unsafe_allow_html=True)
st.info("The post stays **Available** on the public map until a scrap dealer reserves it.")

if st.button("Publish for pickup", type="primary", use_container_width=True):
    items = [{"category": cat, "description": cat, "quantity": 1, "weight_kg": 0} for cat in picked]
    if custom.strip():
        items.append({"category": "Other", "description": custom.strip(), "quantity": 1, "weight_kg": 0})
    listing, err = create_listing(
        user,
        address,
        st.session_state.pin_lat,
        st.session_state.pin_lon,
        items,
        total_weight_kg=float(weight),
        photo=photo,
    )
    if err:
        st.error(err)
    else:
        st.session_state["post_checklist"] = ["Mobiles"]
        st.session_state["post_custom"] = ""
        st.session_state["post_weight"] = 2.0
        st.success(f"Published. Dealers can see pickup #{listing['id']} on the map.")
        st.session_state.selected_listing_id = listing["id"]

st.divider()
st.markdown("### My pickup posts")
mine = resident_listings(user["id"])
if not mine:
    st.caption("You have not published a post yet.")
else:
    for row in mine:
        badge = row["status"]
        items_txt = "; ".join(
            f"{i.get('description') or i.get('category')}" for i in row["items"]
        )
        photo_path = row.get("photo_path") or ""
        if photo_path:
            full = APP_DIR / photo_path
            if full.exists():
                st.image(str(full), width=160)
        st.markdown(
            f"""<div class="listing-card">
            <span class="badge badge-{badge}">{badge}</span>
            <h4>{items_txt}</h4>
            <div class="muted">{row.get('address','')} · {row['total_weight_kg']} kg</div>
            <div class="muted">{row['lat']:.5f}, {row['lon']:.5f}</div>
            </div>""",
            unsafe_allow_html=True,
        )

nav_button("Open pickup map", "Live Map", key="post_to_map")
render_footer()
