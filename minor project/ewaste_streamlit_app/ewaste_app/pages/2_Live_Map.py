"""Live e-waste map — clustered listings, heatmap, filters, OSRM navigation."""

import streamlit as st
from geopy.distance import geodesic

from shared.db import CATEGORIES, claim_listing, collect_listing, dealer_active_pickups, get_listing, list_listings
from shared.map_component import (
    consume_map_event,
    fetch_osrm_route,
    google_directions_url,
    listings_for_map,
    render_ewaste_map,
)
from shared.utils import APP_DIR, find_real_nearby_centers, geocode_location, init_page, nav_button, page_banner, render_footer

init_page()

page_banner(
    "Pickup map",
    "Available posts only. Cluster numbers show how many listings sit in one area. Heat shows where weight is stacked.",
)

user = st.session_state.get("user")
is_dealer = bool(user and user.get("role") == "dealer")
is_resident = bool(user and user.get("role") == "resident")
is_govt = bool(user and user.get("role") == "government")

if is_govt:
    st.info("Monitor view. Only a **Scrap Dealer** can reserve a pickup.")
elif is_dealer:
    st.info("Set your area, open a pin, then **Accept Pickup** (Available → Reserved) → **Get Directions** → **Mark Collected**.")
elif not user:
    st.warning("Anyone can view Available posts. Login as a **Scrap Dealer** to reserve a pickup.")

map_mode = st.radio(
    "What do you want to see?",
    ["Waiting pickups", "Registered recyclers"],
    horizontal=True,
)


def _origin():
    lat, lon = st.session_state.get("dealer_lat"), st.session_state.get("dealer_lon")
    if lat is None or lon is None:
        return None
    return [float(lat), float(lon)]


def _with_distance(rows, origin):
    if not origin:
        return rows
    out = []
    for row in rows:
        item = dict(row)
        item["distance_km"] = geodesic((origin[0], origin[1]), (row["lat"], row["lon"])).km
        out.append(item)
    out.sort(key=lambda r: r["distance_km"])
    return out


if map_mode == "Waiting pickups":
    f1, f2, f3, f4 = st.columns([1.2, 1, 1, 1.4])
    with f1:
        category = st.selectbox("What to collect?", ["All"] + CATEGORIES)
    with f2:
        radius_km = st.slider("How far? (km)", 1, 25, 5)
    with f3:
        view = st.selectbox("Map style", ["Pins and heat zones", "Pins only", "Heat zones only"])
    with f4:
        city_q = st.text_input("Your city or area", value=st.session_state.get("map_query", "Pune, Maharashtra"))

    b1, b2, b3 = st.columns(3)
    with b1:
        if st.button("Set my area", use_container_width=True):
            geo = geocode_location(city_q)
            if geo:
                st.session_state.map_query = city_q
                st.session_state.dealer_lat = geo["lat"]
                st.session_state.dealer_lon = geo["lon"]
                st.success(f"Area set: {geo['address']}")
            else:
                st.error("City not found. Type Pune, Mumbai, Delhi… or use GPS on the map.")
    with b2:
        st.caption("Or tap **Use my GPS** on the map (bottom-left).")
    with b3:
        if is_resident:
            nav_button("Post my e-waste", "Post E-Waste", key="map_to_post")
        elif not user:
            nav_button("Login to collect", "Login", key="map_to_login")

    origin = _origin()
    available = list_listings(status="available", category=category)
    claimed_mine = dealer_active_pickups(user["id"]) if is_dealer else []
    merged = {row["id"]: row for row in available}
    for row in claimed_mine:
        merged[row["id"]] = row
    rows = _with_distance(list(merged.values()), origin)
    if origin:
        rows = [r for r in rows if r["distance_km"] <= radius_km]

    total_kg = round(sum(r.get("total_weight_kg") or 0 for r in rows), 1)
    m1, m2, m3 = st.columns(3)
    m1.metric("Pickups nearby", len(rows))
    m2.metric("Total weight (kg)", total_kg)
    m3.metric("Search distance", f"{radius_km} km")

    show_heat = view != "Pins only"
    show_clusters = view != "Heat zones only"
    selected_id = st.session_state.get("selected_listing_id")
    route_info = st.session_state.get("route_info")
    center = origin or [18.5204, 73.8567]

    event = render_ewaste_map(
        listings=listings_for_map(rows, user),
        mode="browse",
        center=center,
        zoom=12 if origin else 11,
        origin=origin,
        route_coords=(route_info or {}).get("coords") or [],
        radius_km=radius_km,
        show_heat=show_heat,
        show_clusters=show_clusters,
        selected_id=selected_id,
        key="live_map",
    )
    evt = consume_map_event(event, "_live_event_id")
    if evt:
        action = evt.get("action")
        if action == "select" and evt.get("listing_id"):
            st.session_state.selected_listing_id = int(evt["listing_id"])
            st.session_state.route_info = None
            st.rerun()
        if action == "gps" and evt.get("lat") is not None:
            st.session_state.dealer_lat = float(evt["lat"])
            st.session_state.dealer_lon = float(evt["lon"])
            st.success("GPS set. Distances and routes will use this point.")
            st.rerun()
        if action == "gps_error":
            st.warning(evt.get("message") or "GPS failed.")
        if action == "claim" and evt.get("listing_id"):
            if not is_dealer:
                st.warning("Login as a Scrap Dealer to reserve a pickup.")
            else:
                ok, msg = claim_listing(int(evt["listing_id"]), user)
                if ok:
                    st.session_state.selected_listing_id = int(evt["listing_id"])
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

    st.caption("Green = Available · Orange = your Reserved job · Collected pins are removed from this map.")

    selected = get_listing(selected_id) if selected_id else None
    if selected and origin:
        selected = dict(selected)
        selected["distance_km"] = geodesic(
            (origin[0], origin[1]), (selected["lat"], selected["lon"])
        ).km

    left, right = st.columns([1.15, 1])
    with left:
        st.markdown("**Pickup list**")
        if not rows:
            st.info("Nothing in this area. Increase distance, change item type, or set your city.")
        for row in rows[:12]:
            dist = f" · {row['distance_km']:.1f} km" if row.get("distance_km") is not None else ""
            items_txt = "; ".join(
                f"{i.get('quantity', 1)} {i.get('description') or i.get('category')}" for i in row["items"]
            )
            if st.button(f"#{row['id']} · {items_txt[:48]}{dist}", key=f"pick_{row['id']}", use_container_width=True):
                st.session_state.selected_listing_id = row["id"]
                st.session_state.route_info = None
                st.rerun()

    with right:
        st.markdown("**Selected pickup**")
        if not selected:
            st.caption("Tap a pin or a row on the left to see items and contact number.")
        else:
            items_html = "".join(
                f"<li>{i.get('quantity', 1)} × {i.get('description') or i.get('category')} "
                f"({i.get('weight_kg', 0)} kg) — {i.get('category')}</li>"
                for i in selected["items"]
            )
            dist_html = (
                f"{selected['distance_km']:.2f} km straight-line"
                if selected.get("distance_km") is not None
                else "Set your GPS to measure distance"
            )
            st.markdown(
                f"""<div class="listing-card">
                <span class="badge badge-{selected['status']}">{selected['status']}</span>
                <h4>{selected.get('address') or 'Pinned location'}</h4>
                <div class="muted">{selected.get('poster_name')} · {selected.get('poster_phone') or 'no phone'}</div>
                <div class="muted">{dist_html} · {selected['total_weight_kg']} kg total</div>
                <ul class="muted">{items_html}</ul>
                </div>""",
                unsafe_allow_html=True,
            )

            if route_info:
                st.success(
                    f"Driving route: **{route_info['distance_km']} km** · about "
                    f"**{route_info['duration_min']} minutes**"
                )

            photo_path = selected.get("photo_path") or ""
            if photo_path:
                full = APP_DIR / photo_path
                if full.exists():
                    st.image(str(full), caption="Seller photo", use_container_width=True)

            c1, c2, c3 = st.columns(3)
            with c1:
                st.link_button(
                    "Get Directions",
                    google_directions_url(selected["lat"], selected["lon"], origin),
                    use_container_width=True,
                )
                if origin and st.button("Show route on map", use_container_width=True):
                    info = fetch_osrm_route(
                        (origin[0], origin[1]), (selected["lat"], selected["lon"])
                    )
                    if info:
                        st.session_state.route_info = info
                        st.rerun()
                    else:
                        st.error("Route service is busy. Use Get Directions instead.")
            with c2:
                if is_dealer and selected["status"] == "available":
                    if st.button("Accept Pickup", type="primary", use_container_width=True):
                        ok, msg = claim_listing(selected["id"], user)
                        if ok:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)
                elif is_govt:
                    st.caption("Monitor only.")
                elif not user:
                    st.caption("Scrap Dealer login needed to reserve.")
            with c3:
                reserved = selected["status"] in ("reserved", "claimed")
                if is_dealer and reserved and selected.get("claimed_by") == user["id"]:
                    if st.button("Mark Collected", use_container_width=True):
                        ok, msg = collect_listing(selected["id"], user)
                        if ok:
                            st.session_state.route_info = None
                            st.session_state.selected_listing_id = None
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)

    if is_dealer:
        st.markdown("### My jobs today")
        jobs = dealer_active_pickups(user["id"])
        if not jobs:
            st.caption("No reserved jobs yet. Open a green pin and tap **Accept Pickup**.")
        else:
            for job in jobs:
                items_txt = "; ".join(
                    f"{i.get('quantity', 1)} {i.get('description') or i.get('category')}" for i in job["items"]
                )
                jc1, jc2 = st.columns([3, 1])
                with jc1:
                    st.markdown(f"**#{job['id']}** {items_txt}  \n{job.get('address','')} · {job['total_weight_kg']} kg")
                with jc2:
                    if st.button("Open", key=f"open_job_{job['id']}", use_container_width=True):
                        st.session_state.selected_listing_id = job["id"]
                        st.rerun()

else:
    st.caption("Search authorised / mapped recycling centres in OpenStreetMap.")
    o1, o2, o3 = st.columns([2, 1, 1])
    with o1:
        osm_q = st.text_input("City", value=st.session_state.get("map_query", "Pune, Maharashtra"), key="osm_city")
    with o2:
        osm_type = st.selectbox("Type", ["All", "Recycling Center", "Scrap Dealer"])
    with o3:
        osm_r = st.slider("OSM radius (km)", 5, 50, 15, key="osm_r")
    if st.button("Find recycling centres", type="primary"):
        with st.spinner("Searching OpenStreetMap…"):
            geo, places, err = find_real_nearby_centers(osm_q, osm_type, osm_r)
        st.session_state.map_geo = geo
        st.session_state.map_places = places
        st.session_state.map_error = err
        st.session_state.map_query = osm_q

    geo = st.session_state.get("map_geo")
    places = st.session_state.get("map_places") or []
    err = st.session_state.get("map_error")
    if err:
        st.error(err)
    elif places and geo:
        osm_markers = [
            {"name": p["name"], "lat": p["lat"], "lon": p["lon"], "address": p.get("address", "")}
            for p in places
        ]
        render_ewaste_map(
            listings=[],
            osm_places=osm_markers,
            mode="browse",
            center=[geo["lat"], geo["lon"]],
            origin=[geo["lat"], geo["lon"]],
            zoom=12,
            show_heat=False,
            show_clusters=False,
            key="osm_map",
        )
        for p in places[:8]:
            st.markdown(f"**{p['name']}** · {p.get('type','')} · {p.get('distance_km', 0):.1f} km")
    else:
        st.info("Type a city and tap **Find recycling centres**.")

render_footer()
