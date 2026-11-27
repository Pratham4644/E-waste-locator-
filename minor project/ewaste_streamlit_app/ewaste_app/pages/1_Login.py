"""Login and signup — Seller (post) or Scrap Dealer (collect)."""

import streamlit as st

from shared.db import authenticate, create_user
from shared.utils import go_to_page, init_page, nav_button, page_banner, render_footer, role_label

init_page()

page_banner(
    "Login / Signup",
    "Choose Seller to post e-waste, or Scrap Dealer to collect nearby pickups.",
)

user = st.session_state.get("user")
if user:
    st.success(f"You are signed in as **{user['name']}** ({role_label(user['role'])}).")
    c1, c2 = st.columns(2)
    with c1:
        if user["role"] == "resident":
            nav_button("Post e-waste", "Post E-Waste", key="login_to_post")
        else:
            nav_button("Open pickup map", "Live Map", key="login_to_map")
    with c2:
        if st.button("Log out", key="login_page_logout", use_container_width=True):
            st.session_state["user"] = None
            st.rerun()
    render_footer()
    st.stop()

st.markdown(
    """
    <div class="demo-box">
    <strong>Demo accounts</strong> — password <code>demo123</code><br>
    Seller: <code>resident</code> &nbsp;·&nbsp;
    Scrap Dealer: <code>dealer</code>
    </div>
    """,
    unsafe_allow_html=True,
)

ROLE_OPTIONS = ["Seller (posting e-waste)", "Scrap Dealer (collecting e-waste)"]
intended = st.session_state.get("intended_role")
default_role = "Scrap Dealer (collecting e-waste)" if intended == "dealer" else "Seller (posting e-waste)"

tab_login, tab_register = st.tabs(["Login", "Signup"])

with tab_login:
    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Login", type="primary", use_container_width=True)
    if submitted:
        account, err = authenticate(username, password)
        if err:
            st.error("Login failed. Check username and password, or create a new account.")
        else:
            st.session_state["user"] = account
            if account["role"] == "resident":
                go_to_page("Post E-Waste")
            else:
                go_to_page("Live Map")

with tab_register:
    with st.form("register_form"):
        name = st.text_input("Your name / shop name")
        username = st.text_input("Choose a username")
        phone = st.text_input("Mobile number")
        role_choice = st.radio(
            "I am a",
            ROLE_OPTIONS,
            index=ROLE_OPTIONS.index(default_role),
        )
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Create account", type="primary", use_container_width=True)
    if submitted:
        role = "dealer" if "Scrap Dealer" in role_choice else "resident"
        account, err = create_user(username, password, role, name, phone)
        if err:
            st.error(err)
        else:
            st.session_state["user"] = account
            go_to_page("Post E-Waste" if role == "resident" else "Live Map")

render_footer()
