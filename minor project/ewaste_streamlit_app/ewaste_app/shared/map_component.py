"""Leaflet map wrapper (heat + cluster + Turf.js + OSRM) and routing helper."""

from __future__ import annotations

from pathlib import Path

import requests
import streamlit.components.v1 as components

COMPONENT_DIR = Path(__file__).resolve().parent / "leaflet_component"

_ewaste_map = components.declare_component("ewaste_leaflet", path=str(COMPONENT_DIR))

OSRM_URL = "https://router.project-osrm.org/route/v1/driving"
PUNE_CENTER = [18.5204, 73.8567]


def listings_for_map(rows: list[dict], viewer: dict | None = None) -> list[dict]:
    """Slim JSON payload for the Leaflet component."""
    viewer_id = (viewer or {}).get("id")
    is_dealer = (viewer or {}).get("role") == "dealer"
    payload = []
    for row in rows:
        status = "reserved" if row["status"] == "claimed" else row["status"]
        payload.append({
            "id": row["id"],
            "name": _listing_title(row),
            "lat": float(row["lat"]),
            "lon": float(row["lon"]),
            "status": status,
            "address": row.get("address") or "",
            "total_weight_kg": float(row.get("total_weight_kg") or 0),
            "item_count": int(row.get("item_count") or 0),
            "primary_category": row.get("primary_category") or "Other",
            "categories": row.get("categories") or [],
            "items": row.get("items") or [],
            "poster_name": row.get("poster_name") or "",
            "mine": bool(viewer_id and row.get("claimed_by") == viewer_id),
            "can_claim": bool(is_dealer and status == "available"),
        })
    return payload


def google_directions_url(dest_lat: float, dest_lon: float, origin: list[float] | None = None) -> str:
    """Free Google Maps turn-by-turn link (opens in browser / Maps app)."""
    dest = f"{dest_lat},{dest_lon}"
    url = (
        "https://www.google.com/maps/dir/?api=1"
        f"&destination={dest}&travelmode=driving"
    )
    if origin:
        url += f"&origin={origin[0]},{origin[1]}"
    return url


def _listing_title(row: dict) -> str:
    items = row.get("items") or []
    if not items:
        return f"Listing #{row['id']}"
    parts = []
    for item in items[:2]:
        qty = item.get("quantity") or 1
        desc = item.get("description") or item.get("category")
        parts.append(f"{qty} {desc}")
    extra = f" +{len(items) - 2} more" if len(items) > 2 else ""
    return ", ".join(parts) + extra


def render_ewaste_map(
    listings: list[dict] | None = None,
    osm_places: list[dict] | None = None,
    mode: str = "browse",
    center: list[float] | None = None,
    zoom: int = 12,
    pin: list[float] | None = None,
    origin: list[float] | None = None,
    route_coords: list | None = None,
    radius_km: float = 5,
    show_heat: bool = True,
    show_clusters: bool = True,
    selected_id: int | None = None,
    key: str = "ewaste_map",
):
    """Render the custom Leaflet map and return the last user event (or None)."""
    return _ewaste_map(
        listings=listings or [],
        osm_places=osm_places or [],
        mode=mode,
        center=center or PUNE_CENTER,
        zoom=zoom,
        pin=pin,
        origin=origin,
        route_coords=route_coords or [],
        radius_km=float(radius_km),
        show_heat=bool(show_heat),
        show_clusters=bool(show_clusters),
        selected_id=selected_id,
        key=key,
        default=None,
    )


def consume_map_event(event, state_key: str = "_map_event_id"):
    """Return a new map event once; ignore repeats on Streamlit reruns."""
    import streamlit as st

    if not event or not isinstance(event, dict):
        return None
    eid = event.get("id")
    if not eid or eid == st.session_state.get(state_key):
        return None
    st.session_state[state_key] = eid
    return event


def fetch_osrm_route(origin: tuple[float, float], dest: tuple[float, float]) -> dict | None:
    """Road route via the public OSRM demo server. origin/dest are (lat, lon)."""
    o_lat, o_lon = origin
    d_lat, d_lon = dest
    url = f"{OSRM_URL}/{o_lon},{o_lat};{d_lon},{d_lat}"
    try:
        resp = requests.get(
            url,
            params={"overview": "full", "geometries": "geojson"},
            timeout=12,
            headers={"User-Agent": "ewaste_recycling_guidance/1.0"},
        )
        resp.raise_for_status()
        data = resp.json()
    except (requests.RequestException, ValueError):
        return None
    routes = data.get("routes") or []
    if not routes:
        return None
    route = routes[0]
    coords = [[lat, lon] for lon, lat in route.get("geometry", {}).get("coordinates", [])]
    return {
        "distance_km": round(route["distance"] / 1000, 2),
        "duration_min": round(route["duration"] / 60, 1),
        "coords": coords,
    }
