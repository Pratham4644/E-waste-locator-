"""Shared styles, constants, map search, and model helpers."""

import os
import sys
import time
from pathlib import Path

import requests
import streamlit as st
from geopy.distance import geodesic
from geopy.geocoders import Nominatim
from PIL import Image


def current_user():
    return st.session_state.get("user")

APP_DIR = Path(__file__).resolve().parent.parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

NOMINATIM_AGENT = "ewaste_recycling_guidance/1.0"
OVERPASS_URL = "https://overpass-api.de/api/interpreter"
DEFAULT_MODEL_PATH = str(APP_DIR / "best.pt")

CONDITIONS = ["Usable", "Better", "Trash"]
ICONS = {"Usable": "", "Better": "", "Trash": ""}
MEANINGS = {
    "Usable": "Works fine — ready to reuse as-is.",
    "Better": "Repairable — has salvage value with some work.",
    "Trash": "Beyond repair — send to recycling only.",
}
DEVICES = [
    "Battery", "Keyboard", "Microwave", "Mobile", "Mouse",
    "PCB", "Player", "Printer", "Television",
]
# Multipage routes (do not use st.page_link on app.py — it causes KeyError)
PAGE_ROUTES = {
    "Home": "app.py",
    "Login": "pages/1_Login.py",
    "Live Map": "pages/2_Live_Map.py",
    "Map Search": "pages/2_Live_Map.py",
    "ML Classifier": "pages/3_ML_Classifier.py",
    "About E-Waste": "pages/4_About_E-Waste.py",
    "Contribution": "pages/5_Contribution.py",
    "Post E-Waste": "pages/6_Post_E_Waste.py",
}

ROLE_LABELS = {
    "resident": "Seller",
    "dealer": "Scrap Dealer",
    "government": "Government Officer",
}


def role_label(role: str | None) -> str:
    return ROLE_LABELS.get(role or "", "Guest")

SEARCH_QUERIES = {
    "Recycling Center": [
        "e-waste recycling",
        "electronic waste recycling",
        "e waste collection center",
    ],
    "Scrap Dealer": [
        "scrap dealer electronic waste",
        "e-waste scrap dealer",
        "kabadi scrap metal",
    ],
    "All": [
        "e-waste recycling",
        "electronic waste recycling",
        "scrap dealer electronic waste",
        "e-waste scrap",
    ],
}


def apply_styles():
    st.markdown(
        """
<style>
@import url("https://fonts.googleapis.com/css2?family=Source+Sans+3:wght@400;600;700&display=swap");
:root {
    --navy: #1e3a5f; --navy-deep: #16304f; --ink: #243040;
    --muted: #5c6b7a; --line: #d5dde6; --paper: #ffffff;
    --wash: #eef3f7; --accent: #c45c26; --ok: #1f6b3a;
}
html, body, [class*="css"], .stApp, .stMarkdown, button, input, textarea {
    font-family: "Source Sans 3", "Segoe UI", sans-serif !important;
}
.stApp { background: radial-gradient(1200px 420px at 0% 0%, #e4edf5 0%, var(--wash) 55%) !important; }
@keyframes rise { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }
#MainMenu, footer { visibility: hidden; }
header[data-testid="stHeader"] { display: none !important; }
[data-testid="stToolbar"], [data-testid="stDecoration"],
[data-testid="stStatusWidget"], .stAppDeployButton,
[data-testid="stLogo"], [data-testid="stSidebarNav"],
[data-testid="stSidebarNavItems"],
[data-testid="stHeaderActionElements"] { display: none !important; }
.stMarkdown h1, .stMarkdown h2, .stMarkdown h3 { color: var(--navy); letter-spacing: -0.01em; }
.stMarkdown h3 { font-size: 1.15rem !important; margin-top: 0.4rem !important; }
.block-container { padding-top: 1rem; max-width: 1120px; }

.page-hero, .section-panel, .info-card, .action-tile, .feature-card,
.result-card, .recycle-card, .place-card, .empty-box, .stat-box,
.listing-card, .demo-box {
    animation: rise .35s ease both;
    background: var(--paper);
    border: 1px solid var(--line);
    border-radius: 12px;
    box-shadow: 0 8px 22px rgba(22, 48, 79, 0.06);
}
.page-hero { overflow: hidden; padding: 0; margin-bottom: 18px; }
.page-hero .kicker {
    background: linear-gradient(90deg, var(--navy) 0%, #2a527c 100%);
    color: #fff; font-size: 12px; margin: 0; padding: 9px 18px;
    font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase;
}
.page-hero h1 {
    font-size: 26px; font-weight: 700; color: var(--navy);
    margin: 0; padding: 16px 18px 4px;
}
.page-hero p {
    color: var(--muted); font-size: 15px; line-height: 1.55;
    margin: 0; padding: 4px 18px 16px;
    border-top: none;
}
.page-hero h1 + p { border-top: 0; }
.page-hero { border-bottom: 3px solid var(--accent); }

.section-panel { padding: 16px 18px; margin-bottom: 16px; }
.info-card { padding: 16px; height: 100%; transition: transform .18s ease, box-shadow .18s ease; }
.info-card:hover { transform: translateY(-3px); box-shadow: 0 12px 28px rgba(22, 48, 79, 0.1); }
.info-card h3 { font-size: 15px; color: var(--navy); margin: 0 0 8px 0; }
.info-card p { font-size: 14px; color: var(--ink); line-height: 1.55; margin: 0; }

.action-tile { padding: 0; min-height: 148px; overflow: hidden; transition: transform .18s ease, box-shadow .18s ease; }
.action-tile:hover { transform: translateY(-3px); box-shadow: 0 12px 28px rgba(22, 48, 79, 0.1); }
.action-tile .tile-title, .action-tile h3 {
    margin: 0 !important; background: linear-gradient(90deg, var(--navy), #2a527c);
    color: #fff !important; font-size: 15px !important; font-weight: 700; padding: 11px 16px;
}
.page-hero .kicker, .sb-brand-bar { color: #fff !important; }
.action-tile p { margin: 0; color: var(--ink); font-size: 14px; line-height: 1.5; padding: 14px 16px 16px; }

.feature-card { padding: 16px; height: 100%; }
.feature-title { font-weight: 700; color: var(--navy); font-size: 15px; margin-bottom: 6px; }
.feature-desc { font-size: 14px; color: var(--ink); line-height: 1.5; }

.result-card, .recycle-card, .place-card, .empty-box { padding: 16px 18px; margin-top: 12px; }
.condition-usable { color: var(--ok); }
.condition-better { color: var(--accent); }
.condition-trash { color: #8b0000; }
.condition-title { font-size: 22px; font-weight: 700; margin-bottom: 4px; }
.conf-label {
    font-size: 11px; letter-spacing: 0.08em; text-transform: uppercase;
    color: var(--muted); margin: 12px 0 8px;
}
.bar-row { display: flex; align-items: center; gap: 8px; margin-bottom: 8px; }
.bar-name { width: 70px; font-size: 13px; color: var(--ink); }
.bar-track { flex: 1; height: 10px; background: #e6ecf2; overflow: hidden; border-radius: 99px; }
.bar-fill-usable, .bar-fill-better, .bar-fill-trash { height: 100%; border-radius: 99px; transition: width .4s ease; }
.bar-fill-usable { background: var(--ok); }
.bar-fill-better { background: var(--accent); }
.bar-fill-trash { background: #8b0000; }
.bar-pct { width: 44px; text-align: right; font-size: 12px; color: var(--muted); }
.divider { border: none; border-top: 1px solid var(--line); margin: 12px 0; }
.result-meta { font-size: 14px; color: var(--ink); }
.recycle-guidance {
    background: #f7fafc; border-left: 3px solid var(--navy);
    padding: 10px 12px; font-size: 14px; color: var(--ink); line-height: 1.5; border-radius: 0 8px 8px 0;
}
.place-row { padding: 8px 0; border-bottom: 1px solid #e6ecf2; font-size: 14px; color: var(--ink); }
.place-row:last-child { border-bottom: none; }
.place-meta { color: var(--muted); font-size: 12px; }
.place-dist { color: var(--navy); font-weight: 700; }
.tag {
    display: inline-block; background: #f3f7fb; border: 1px solid var(--line);
    padding: 3px 10px; font-size: 12px; color: var(--navy); margin: 2px; border-radius: 999px;
}
.stat-box { padding: 14px 16px; text-align: left; border-top: 3px solid var(--navy); }
.stat-num { font-size: 26px; font-weight: 700; color: var(--navy); letter-spacing: -0.03em; }
.stat-lbl { font-size: 12px; color: var(--muted); margin-top: 4px; }

div[data-testid="stButton"] > button,
button[kind="primary"], button[kind="secondary"],
.stFormSubmitButton button, .stLinkButton a {
    background: var(--navy) !important; color: #fff !important;
    border: 0 !important; border-radius: 10px !important;
    font-weight: 600 !important; min-height: 40px !important; font-size: 14px !important;
    box-shadow: 0 6px 14px rgba(22, 48, 79, 0.16) !important;
    transition: transform .15s ease, background .15s ease, box-shadow .15s ease !important;
}
div[data-testid="stButton"] > button:hover,
.stFormSubmitButton button:hover, .stLinkButton a:hover {
    background: var(--navy-deep) !important;
    transform: translateY(-1px);
    box-shadow: 0 10px 18px rgba(22, 48, 79, 0.2) !important;
}
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #f7fafc 0%, #eef3f7 100%) !important;
    border-right: 1px solid var(--line) !important;
}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h3,
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] { color: var(--ink) !important; }
[data-testid="stSidebar"] div[data-testid="stButton"] > button {
    background: #fff !important; color: var(--navy) !important;
    border: 1px solid var(--line) !important; border-radius: 10px !important;
    text-align: left !important; justify-content: flex-start !important;
    font-weight: 600 !important; min-height: 38px !important;
    box-shadow: 0 2px 8px rgba(22, 48, 79, 0.05) !important;
}
[data-testid="stSidebar"] div[data-testid="stButton"] > button:hover {
    background: var(--navy) !important; color: #fff !important;
}
.sb-brand { border: 1px solid var(--line); margin-bottom: 14px; overflow: hidden; border-radius: 12px; box-shadow: 0 8px 18px rgba(22,48,79,.08); }
.sb-brand-bar {
    background: linear-gradient(90deg, var(--navy), #2a527c); color: #fff;
    font-size: 12px; font-weight: 700; letter-spacing: 0.06em; padding: 12px 14px;
}
.sb-brand-sub { font-size: 13px; color: var(--muted); padding: 10px 14px; background: #fff; }
[data-testid="stTextInput"] input, [data-testid="stNumberInput"] input,
[data-testid="stTextArea"] textarea, [data-baseweb="select"] > div {
    border-radius: 10px !important;
}
button[data-baseweb="tab"] {
    border-radius: 8px 8px 0 0 !important; font-size: 14px !important;
}
[data-testid="stAlert"] { border-radius: 10px !important; border: 1px solid var(--line) !important; }
[data-testid="stImage"] img { border: 1px solid var(--line); border-radius: 10px; }

.site-footer {
    text-align: left; padding: 16px 0; margin-top: 28px;
    font-size: 13px; color: var(--muted); border-top: 1px solid var(--line);
}
.badge {
    display: inline-block; padding: 3px 9px; font-size: 11px; font-weight: 700;
    text-transform: uppercase; border-radius: 999px; letter-spacing: 0.04em;
}
.badge-available { background: #e7f4ea; color: var(--ok); }
.badge-claimed, .badge-reserved { background: #f8eee6; color: var(--accent); }
.badge-collected { background: #eef1f4; color: #445; }
.dir-link {
    display: inline-block; margin-top: 8px; padding: 8px 12px;
    background: var(--navy); color: #fff !important; text-decoration: none;
    font-size: 13px; font-weight: 700; border-radius: 10px;
}
.role-chip {
    display: inline-block; background: #e8f0f8; color: var(--navy);
    padding: 3px 10px; font-size: 11px; font-weight: 700; border-radius: 999px;
}
.listing-card { padding: 12px 14px; margin-bottom: 10px; }
.listing-card h4 { margin: 6px 0 4px; color: var(--navy); font-size: 15px; }
.muted { color: var(--muted); font-size: 13px; line-height: 1.5; }
.demo-box { padding: 12px 16px; font-size: 14px; color: var(--ink); border-left: 4px solid var(--accent); }
.step-num {
    display: inline-flex; align-items: center; justify-content: center;
    width: 22px; height: 22px; border-radius: 50%; background: var(--navy); color: #fff;
    font-size: 12px; font-weight: 700; margin-right: 8px;
}
.help-line { font-size: 12px; color: var(--muted); margin-top: 12px; }
.sn-event {
    border-left: 3px solid var(--navy); padding: 8px 12px; margin: 0 0 10px 8px;
    background: #f7fafc; border-radius: 0 10px 10px 0;
}
.sn-event .when { font-size: 12px; color: var(--muted); }
.sn-event h4 { margin: 2px 0 4px; color: var(--navy); font-size: 14px; }
.session-bar {
    background: #fff; border: 1px solid var(--line); border-radius: 10px;
    padding: 10px 14px; margin-bottom: 14px; color: var(--ink); font-size: 14px;
    box-shadow: 0 4px 12px rgba(22,48,79,.05);
}
.how-grid { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 12px; }
.how-step { background: #f7fafc; border-radius: 10px; padding: 12px 14px; }
.how-step b { display: block; color: var(--navy); margin-bottom: 4px; }
@media (max-width: 800px) { .how-grid { grid-template-columns: 1fr; } }
</style>
        """,
        unsafe_allow_html=True,
    )


def page_banner(title: str, subtitle: str, icon: str = ""):
    st.markdown(
        f"""
        <div class="page-hero">
            <p class="kicker">Municipal E-Waste Collection Portal</p>
            <h1>{title}</h1>
            <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_footer():
    st.markdown(
        """
        <div class="site-footer">
            E-Waste Collection Portal · For municipal bodies, authorised dealers and citizens ·
            Helpline: contact your local municipal e-waste cell
        </div>
        """,
        unsafe_allow_html=True,
    )


def init_session_state():
    """Default session keys so every page works on first visit."""
    defaults = {
        "map_query": "Pune, Maharashtra, India",
        "map_geo": None,
        "map_places": [],
        "map_error": None,
        "has_result": False,
        "result": None,
        "conf": None,
        "last_upload_id": None,
        "feedbacks": [],
        "user": None,
        "pin_lat": 18.5204,
        "pin_lon": 73.8567,
        "dealer_lat": None,
        "dealer_lon": None,
        "selected_listing_id": None,
        "route_info": None,
        "post_items": [{"category": "Mobiles", "description": "", "quantity": 1, "weight_kg": 0.5}],
        "sn_query": "",
        "sn_looked_up": None,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def go_to_page(page_name: str):
    """Navigate between pages using st.switch_page (works with app.py as home)."""
    path = PAGE_ROUTES.get(page_name)
    if path:
        st.switch_page(path)


def nav_button(label: str, page_name: str, key=None):
    """Render a button that navigates to another page."""
    if st.button(label, key=key, use_container_width=True):
        go_to_page(page_name)


def render_sidebar():
    """Simple sidebar for field staff, dealers, and officers."""
    with st.sidebar:
        st.markdown(
            """<div class="sb-brand">
            <div class="sb-brand-bar">E-WASTE COLLECTION PORTAL</div>
            <div class="sb-brand-sub">Municipal pickup desk</div>
            </div>""",
            unsafe_allow_html=True,
        )
        user = current_user()
        if user:
            st.markdown(
                f"**{user['name']}**  \n<span class='role-chip'>{role_label(user['role'])}</span>",
                unsafe_allow_html=True,
            )
            if st.button("Log out", key="sidebar_logout", use_container_width=True):
                st.session_state["user"] = None
                st.rerun()
        else:
            if st.button("Login / Register", key="sidebar_login", use_container_width=True):
                go_to_page("Login")

        st.markdown("**Open a page**")
        nav_button("Home", "Home", key="sb_home")
        role = (user or {}).get("role")
        if role not in ("dealer", "government"):
            nav_button("Post e-waste", "Post E-Waste", key="sb_post")
        nav_button("Pickup map", "Live Map", key="sb_map")
        nav_button("Check a device", "ML Classifier", key="sb_ml")
        nav_button("Help & awareness", "About E-Waste", key="sb_about")

        st.markdown(
            '<p class="help-line">Need help? Ask your municipal e-waste cell or authorised dealer.</p>',
            unsafe_allow_html=True,
        )

    return get_model_path()


def get_model_path():
    """Resolve YOLO weights path (default file or sidebar upload)."""
    if st.session_state.get("model_path") and os.path.exists(st.session_state["model_path"]):
        return st.session_state["model_path"]
    if os.path.exists(DEFAULT_MODEL_PATH):
        return DEFAULT_MODEL_PATH
    return None


def init_page():
    """Call at top of every page."""
    from shared.db import init_db

    init_db()
    init_session_state()
    apply_styles()
    return render_sidebar()


@st.cache_resource
def load_model(path: str):
    from ultralytics import YOLO
    return YOLO(path)


@st.cache_resource
def get_geocoder():
    return Nominatim(user_agent=NOMINATIM_AGENT)


@st.cache_data(ttl=3600, show_spinner=False)
def geocode_location(query: str):
    geo = get_geocoder()
    loc = geo.geocode(query, country_codes="in", timeout=15)
    if loc is None:
        loc = geo.geocode(query, timeout=15)
    if loc is None:
        return None
    return {
        "lat": loc.latitude,
        "lon": loc.longitude,
        "address": loc.address,
        "display": loc.address.split(",")[0] if loc.address else query,
    }


def _place_key(lat, lon):
    return (round(lat, 4), round(lon, 4))


def _tags_name(tags: dict, fallback: str) -> str:
    return (
        tags.get("name") or tags.get("brand") or tags.get("operator")
        or tags.get("shop") or tags.get("amenity") or fallback
    )


@st.cache_data(ttl=1800, show_spinner=False)
def search_overpass(lat: float, lon: float, radius_km: int, search_type: str):
    radius_m = int(radius_km * 1000)
    filters = []
    if search_type in ("Recycling Center", "All"):
        filters.extend([
            f'node["amenity"="recycling"](around:{radius_m},{lat},{lon});',
            f'way["amenity"="recycling"](around:{radius_m},{lat},{lon});',
            f'node["recycling_type"](around:{radius_m},{lat},{lon});',
        ])
    if search_type in ("Scrap Dealer", "All"):
        filters.extend([
            f'node["shop"="scrap"](around:{radius_m},{lat},{lon});',
            f'node["shop"="scrap_metal"](around:{radius_m},{lat},{lon});',
            f'node["craft"="scrap_metal"](around:{radius_m},{lat},{lon});',
        ])
    if not filters:
        return []
    body = f"[out:json][timeout:45]; ( {"".join(filters)} ); out center 60;"
    try:
        resp = requests.post(
            OVERPASS_URL, data={"data": body}, timeout=50,
            headers={"User-Agent": NOMINATIM_AGENT},
        )
        resp.raise_for_status()
        data = resp.json()
    except requests.RequestException:
        return []

    places = []
    for el in data.get("elements", []):
        tags = el.get("tags") or {}
        if el["type"] == "node":
            plat, plon = el["lat"], el["lon"]
        elif "center" in el:
            plat, plon = el["center"]["lat"], el["center"]["lon"]
        else:
            continue
        kind = "Scrap Dealer" if tags.get("shop") in ("scrap", "scrap_metal") else "Recycling Center"
        addr = ", ".join(
            p for p in [tags.get("addr:street"), tags.get("addr:city")] if p
        ) or tags.get("addr:full", "OpenStreetMap listing")
        places.append({
            "name": _tags_name(tags, kind), "lat": plat, "lon": plon,
            "type": kind, "address": addr, "source": "OpenStreetMap",
        })
    return places


@st.cache_data(ttl=1800, show_spinner=False)
def search_nominatim_pois(lat: float, lon: float, search_type: str, city_hint: str):
    queries = SEARCH_QUERIES.get(search_type, SEARCH_QUERIES["All"])
    found = []
    headers = {"User-Agent": NOMINATIM_AGENT}
    for q in queries:
        params = {"q": f"{q} {city_hint}", "format": "json", "limit": 8,
                  "addressdetails": 1, "lat": lat, "lon": lon}
        try:
            r = requests.get(
                "https://nominatim.openstreetmap.org/search",
                params=params, headers=headers, timeout=15,
            )
            r.raise_for_status()
            time.sleep(1.05)
        except requests.RequestException:
            continue
        for item in r.json():
            try:
                plat, plon = float(item["lat"]), float(item["lon"])
            except (KeyError, ValueError):
                continue
            found.append({
                "name": item.get("display_name", "").split(",")[0] or q.title(),
                "lat": plat, "lon": plon,
                "type": search_type if search_type != "All" else "Recycling Center",
                "address": item.get("display_name", ""),
                "source": "Nominatim",
            })
    return found


def merge_and_rank_places(user_coords, places, limit=15):
    seen, ranked = set(), []
    for p in places:
        key = _place_key(p["lat"], p["lon"])
        if key in seen:
            continue
        seen.add(key)
        p["distance_km"] = geodesic(user_coords, (p["lat"], p["lon"])).km
        ranked.append(p)
    ranked.sort(key=lambda x: x["distance_km"])
    return ranked[:limit]


def find_real_nearby_centers(location_query: str, search_type: str, radius_km: int):
    geo = geocode_location(location_query.strip())
    if geo is None:
        return None, [], "Could not find that location. Try Pune, Mumbai, Delhi, etc."

    user_coords = (geo["lat"], geo["lon"])
    city_hint = geo.get("display", location_query)
    combined = (
        search_overpass(geo["lat"], geo["lon"], radius_km, search_type)
        + search_nominatim_pois(geo["lat"], geo["lon"], search_type, city_hint)
    )
    ranked = merge_and_rank_places(user_coords, combined)
    if not ranked and radius_km < 50:
        combined = search_overpass(geo["lat"], geo["lon"], min(radius_km * 2, 50), search_type) + combined
        ranked = merge_and_rank_places(user_coords, combined)
    if not ranked:
        return geo, [], f"No places found within {radius_km} km. Try a larger radius or bigger city."
    return geo, ranked, None


def render_ml_classifier_page(model):
    st.markdown(
        """
        <div class="section-panel">
            <p style="margin:0;color:#333;font-size:13px">
            Upload a <strong>photo of the device</strong> (phone camera is fine).
            You will get Usable, Repairable, or Recycle-only.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_gallery, tab_camera = st.tabs(["Upload from gallery", "Take a photo"])

    device_image = None
    image_label = ""

    with tab_gallery:
        gallery_img = st.file_uploader(
            "Choose a photo",
            type=["jpg", "jpeg", "png", "webp", "bmp"],
            help="Image of phone, laptop, keyboard, TV, battery, etc.",
            key="ml_image_gallery",
        )
        if gallery_img is not None:
            device_image = gallery_img
            image_label = gallery_img.name

    with tab_camera:
        camera_img = st.camera_input(
            "Take a picture of the e-waste device",
            key="ml_image_camera",
        )
        if camera_img is not None:
            device_image = camera_img
            image_label = "Camera capture"

    if device_image is None:
        st.session_state["has_result"] = False
        st.markdown(
            """<div class="empty-box">
            <p style="color:#555;margin:0">
            Upload a photo or use the camera, then click <strong>Check this photo</strong>.</p></div>""",
            unsafe_allow_html=True,
        )
        return

    upload_id = f"{image_label}_{getattr(device_image, 'size', 0)}"
    if st.session_state.get("last_upload_id") != upload_id:
        st.session_state["last_upload_id"] = upload_id
        st.session_state["has_result"] = False

    img = Image.open(device_image).convert("RGB")
    c1, c2 = st.columns([1, 1])
    with c1:
        st.image(img, caption=image_label, use_container_width=True)
    with c2:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("Check this photo", type="primary", use_container_width=True):
            with st.spinner("Checking the photo…"):
                try:
                    time.sleep(0.2)
                    r = model.predict(img, imgsz=224, verbose=False)[0]
                    if r.probs is None:
                        st.error("Model output is not classification format. Check your `best.pt` file.")
                    else:
                        probs = r.probs
                        top_cond = CONDITIONS[int(probs.top1)]
                        conf = {CONDITIONS[i]: float(probs.data[i]) for i in range(3)}
                        st.session_state["result"] = top_cond
                        st.session_state["conf"] = conf
                        st.session_state["has_result"] = True
                except Exception as exc:
                    st.error(f"Prediction failed: {exc}")

    if st.session_state.get("has_result") and st.session_state.get("conf"):
        top_cond = st.session_state["result"]
        conf = st.session_state["conf"]
        css = f"condition-{top_cond.lower()}"
        st.markdown(
            f"""<div class="result-card"><div class="conf-label">Result</div>
            <div class="condition-title {css}">{top_cond}</div>
            <div class="result-meta">{MEANINGS[top_cond]}</div><hr class="divider">
            <div class="conf-label">Confidence</div>
            <div class="bar-row"><div class="bar-name">Usable</div>
            <div class="bar-track"><div class="bar-fill-usable" style="width:{conf['Usable']*100:.1f}%"></div></div>
            <div class="bar-pct">{conf['Usable']*100:.1f}%</div></div>
            <div class="bar-row"><div class="bar-name">Better</div>
            <div class="bar-track"><div class="bar-fill-better" style="width:{conf['Better']*100:.1f}%"></div></div>
            <div class="bar-pct">{conf['Better']*100:.1f}%</div></div>
            <div class="bar-row"><div class="bar-name">Trash</div>
            <div class="bar-track"><div class="bar-fill-trash" style="width:{conf['Trash']*100:.1f}%"></div></div>
            <div class="bar-pct">{conf['Trash']*100:.1f}%</div></div></div>""",
            unsafe_allow_html=True,
        )
        attach_sn = st.text_input(
            "Save this result against a serial number (optional)",
            value=st.session_state.get("sn_query", ""),
            key="sn_attach_photo",
            placeholder="e.g. SN358791246",
        )
        if st.button("Save photo result to SN", key="save_photo_sn", use_container_width=True):
            from shared.sn_registry import add_device_record

            user = st.session_state.get("user") or {}
            _, err = add_device_record(
                attach_sn,
                "Photo check",
                condition=top_cond,
                note=f"Classifier confidence saved from Check a device. {MEANINGS[top_cond]}",
                recorded_by=user.get("name") or "Guest",
            )
            if err:
                st.error(err)
            else:
                st.session_state["sn_query"] = attach_sn.strip()
                st.success(f"Saved {top_cond} against {attach_sn.strip().upper()}. Open Serial number to see the full record.")
        if top_cond == "Trash":
            st.warning("This device should be **recycled**. Publish a pickup or take it to a registered centre.")
            nav_button("Give for pickup", "Post E-Waste", key="trash_to_map")
