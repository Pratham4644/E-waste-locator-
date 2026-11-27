"""Page 3 — YOLOv8 ML classifier."""

import streamlit as st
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

page_banner(
    "Check a device",
    "Take or upload a photo. The system tells you if it is usable, repairable, or only for recycling.",
)

tags = " ".join(f'<span class="tag">{d}</span>' for d in DEVICES)
st.markdown(f"<p style='font-size:13px;color:#333'><strong>Accepted items:</strong> {tags}</p>", unsafe_allow_html=True)

model_path = get_model_path()
if model_path is None:
    st.error("Photo check is not available on this computer yet. You can still give e-waste on the pickup form.")
    st.info("Upload only a **photo of the device** (phone picture is fine).")
else:
    try:
        model = load_model(model_path)
        render_ml_classifier_page(model)
    except Exception as exc:
        st.error(f"Could not load model: {exc}")
        st.caption("If this keeps failing, use **Give e-waste** and describe the item instead.")

render_footer()
