"""Resident / Office — create an e-waste pickup post."""

import streamlit as st

from shared.db import CATEGORIES, create_listing, resident_listings
from shared.map_component import consume_map_event, render_ewaste_map
from shared.utils import geocode_location, init_page, nav_button, page_banner, render_footer

init_page()

page_banner(
    "Give e-waste for pickup",
    "Write what you have, pin your house or office, and publish. A dealer can then come and collect it.",
)

user = st.session_state.get("user")
if not user:
    st.warning("Please login as a **Citizen / Office** to request a pickup.")
    nav_button("Go to Login", "Login", key="post_need_login")
    render_footer()
    st.stop()

if user["role"] != "resident":
    st.info("Dealers and officers use the **city pickup map**. Only citizens and offices create pickup requests.")
    nav_button("Open city map", "Live Map", key="dealer_to_map")
    render_footer()
    st.stop()

st.markdown('<p><span class="step-num">1</span> <strong>What do you want to give?</strong></p>', unsafe_allow_html=True)
if st.button("Add another item", key="add_item"):
    st.session_state.post_items.append(
        {"category": "Other", "description": "", "quantity": 1, "weight_kg": 1.0}
    )
    st.rerun()

updated = []
for i, item in enumerate(st.session_state.post_items):
    cols = st.columns([2, 3, 1, 1, 0.5])
    with cols[0]:
        cat_default = item.get("category", "Other")
        cat_idx = CATEGORIES.index(cat_default) if cat_default in CATEGORIES else 0
        cat = st.selectbox("Category", CATEGORIES, index=cat_idx, key=f"cat_{i}")
    with cols[1]:
        desc = st.text_input("Description", value=item.get("description", ""), placeholder="e.g. Broken monitor", key=f"desc_{i}")
    with cols[2]:
        qty = st.number_input("Qty", min_value=1, max_value=99, value=int(item.get("quantity") or 1), key=f"qty_{i}")
    with cols[3]:
        wt = st.number_input("kg", min_value=0.1, max_value=500.0, value=float(item.get("weight_kg") or 1.0), step=0.1, key=f"wt_{i}")
    with cols[4]:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("Del", key=f"del_{i}") and len(st.session_state.post_items) > 1:
            continue
    updated.append({"category": cat, "description": desc.strip(), "quantity": int(qty), "weight_kg": float(wt)})

st.session_state.post_items = updated or st.session_state.post_items
total_kg = round(sum(i["weight_kg"] for i in st.session_state.post_items), 2)
st.caption(f"Total estimated weight: **{total_kg} kg**")

st.markdown('<p><span class="step-num">2</span> <strong>Where should the dealer come?</strong></p>', unsafe_allow_html=True)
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
            st.error("Could not geocode that address. Drag the pin instead.")

st.caption("Tap **Use my GPS** on the map, or drag the pin onto your gate / shop.")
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
        st.warning(evt.get("message") or "GPS failed.")

st.caption(f"Pinned at **{st.session_state.pin_lat:.5f}, {st.session_state.pin_lon:.5f}**")

st.markdown('<p><span class="step-num">3</span> <strong>Publish for pickup</strong></p>', unsafe_allow_html=True)
st.info("This request will show as **Available** on the city map so a dealer can find you.")

if st.button("Publish for pickup", type="primary", use_container_width=True):
    items = []
    for item in st.session_state.post_items:
        if not item["description"]:
            item = dict(item)
            item["description"] = f"{item['quantity']} {item['category']}"
        items.append(item)
    listing, err = create_listing(
        user, address, st.session_state.pin_lat, st.session_state.pin_lon, items
    )
    if err:
        st.error(err)
    else:
        st.session_state.post_items = [{"category": "Mobiles", "description": "", "quantity": 1, "weight_kg": 0.5}]
        st.success(f"Published. Dealers can now see pickup #{listing['id']} on the city map.")
        st.session_state.selected_listing_id = listing["id"]

st.divider()
st.markdown("### My pickup requests")
mine = resident_listings(user["id"])
if not mine:
    st.caption("You have not published a request yet.")
else:
    for row in mine:
        badge = row["status"]
        items_txt = "; ".join(
            f"{i.get('quantity', 1)} {i.get('description') or i.get('category')}" for i in row["items"]
        )
        st.markdown(
            f"""<div class="listing-card">
            <span class="badge badge-{badge}">{badge}</span>
            <h4>{items_txt}</h4>
            <div class="muted">{row.get('address','')} · {row['total_weight_kg']} kg</div>
            </div>""",
            unsafe_allow_html=True,
        )

nav_button("Open city map", "Live Map", key="post_to_map")
render_footer()
