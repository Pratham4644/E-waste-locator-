"""Page 3 — YOLOv8 ML classifier and serial-number history."""

from datetime import datetime

import streamlit as st

from shared.sn_registry import (
    add_device_record,
    ensure_device_tables,
    get_device,
    list_device_records,
    normalize_serial,
)
from shared.utils import (
    DEVICES,
    get_model_path,
    init_page,
    load_model,
    page_banner,
    render_footer,
    render_ml_classifier_page,
)

init_page()
ensure_device_tables()

page_banner(
    "Check a device",
    "Check a photo for condition, or scan / type the serial number to open this device's history.",
)

tags = " ".join(f'<span class="tag">{d}</span>' for d in DEVICES)
st.markdown(f"<p style='font-size:13px;color:#333'><strong>Accepted items:</strong> {tags}</p>", unsafe_allow_html=True)

tab_photo, tab_sn = st.tabs(["Photo check", "Serial number"])

with tab_photo:
    model_path = get_model_path()
    if model_path is None:
        st.error("Photo check is not available on this computer yet. You can still look up a serial number.")
        st.info("Upload only a **photo of the device** (phone picture is fine).")
    else:
        try:
            model = load_model(model_path)
            render_ml_classifier_page(model)
        except Exception as exc:
            st.error(f"Could not load model: {exc}")
            st.caption("If this keeps failing, use **Post e-waste** or look up the serial number instead.")

with tab_sn:
    st.markdown(
        """
        <div class="section-panel">
            <p style="margin:0;color:#333;font-size:14px">
            Type the <strong>serial number (SN)</strong> from the back label, IMEI plate, or box.
            You can also photograph the label, then type the number you see.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.caption("Demo numbers: **SN358791246** (phone) · **LPT-A92-4410** (laptop) · **TV-SAM-8821** (TV)")

    sn_col, cam_col = st.columns([1.3, 1])
    with sn_col:
        with st.form("sn_lookup_form"):
            serial = st.text_input(
                "Serial number",
                placeholder="e.g. SN358791246",
            )
            demo_sn = st.selectbox(
                "Or pick a demo SN",
                ["", "SN358791246", "LPT-A92-4410", "TV-SAM-8821"],
            )
            look = st.form_submit_button("Look up history", type="primary", use_container_width=True)
        if look:
            candidate = normalize_serial(serial or demo_sn or "")
            if candidate:
                st.session_state["sn_query"] = candidate
                st.session_state["sn_looked_up"] = candidate
            else:
                st.warning("Enter a serial number to look up.")
    with cam_col:
        st.caption("Photograph the SN label (optional)")
        st.camera_input("Scan serial label", key="sn_label_cam")

    looked = st.session_state.get("sn_looked_up") or ""
    if looked:
        device = get_device(looked)
        records = list_device_records(looked)
        if not device:
            st.info(f"No record yet for **{looked}**. Save a note below to start its history.")
        else:
            st.markdown(
                f"""<div class="result-card">
                <div class="conf-label">Device record</div>
                <div class="condition-title">{device['serial_number']}</div>
                <div class="result-meta">{device.get('brand_model') or 'Model not set'}
                · {device.get('category') or 'Category not set'}</div>
                <div class="muted">First logged {device['created_at'][:10]} · last update {device['updated_at'][:10]}</div>
                </div>""",
                unsafe_allow_html=True,
            )
            if not records:
                st.caption("History is empty. Add the first event below.")
            for rec in records:
                when = rec["created_at"].replace("T", " ")
                try:
                    when = datetime.fromisoformat(rec["created_at"].replace("Z", "+00:00")).strftime("%d %b %Y, %H:%M")
                except ValueError:
                    pass
                cond = f" · {rec['condition']}" if rec.get("condition") else ""
                who = rec.get("recorded_by") or "Desk"
                st.markdown(
                    f"""<div class="sn-event">
                    <div class="when">{when} · {who}</div>
                    <h4>{rec['event_type']}{cond}</h4>
                    <div class="muted">{rec.get('note') or ''}</div>
                    </div>""",
                    unsafe_allow_html=True,
                )

        st.markdown("#### Add to this record")
        user = st.session_state.get("user") or {}
        e1, e2 = st.columns(2)
        with e1:
            event_type = st.selectbox(
                "Event",
                ["Note", "Photo check", "Repair", "Pickup", "Collected", "Registered"],
            )
            condition = st.selectbox("Condition (if known)", ["", "Usable", "Better", "Trash"])
        with e2:
            category = st.selectbox("Category", ["", "Mobiles", "Laptops", "TVs", "Appliances", "Wires", "Other"])
            brand = st.text_input("Brand / model", placeholder="e.g. Dell Latitude 3490")
        note = st.text_area("Note", placeholder="What was found, repaired, or collected")
        if st.button("Save to this SN", use_container_width=True):
            _, err = add_device_record(
                looked or serial,
                event_type,
                condition=condition,
                note=note,
                recorded_by=user.get("name") or "Guest",
                category=category,
                brand_model=brand,
            )
            if err:
                st.error(err)
            else:
                st.session_state["sn_looked_up"] = normalize_serial(looked or serial)
                st.success("Saved. History is updated.")
                st.rerun()

render_footer()
