"""Login and register for citizens, dealers, and officers."""

import streamlit as st

from shared.db import authenticate, create_user
from shared.utils import go_to_page, init_page, nav_button, page_banner, render_footer, role_label

init_page()

page_banner(
    "Login",
    "One login for citizens, authorised dealers, and government officers.",
)

user = st.session_state.get("user")
if user:
    st.success(f"You are signed in as **{user['name']}** ({role_label(user['role'])}).")
    c1, c2 = st.columns(2)
    with c1:
        if user["role"] == "resident":
            nav_button("Give e-waste", "Post E-Waste", key="login_to_post")
        else:
            nav_button("Open city map", "Live Map", key="login_to_map")
    with c2:
        if st.button("Log out", key="login_page_logout", use_container_width=True):
            st.session_state["user"] = None
            st.rerun()
    render_footer()
    st.stop()

st.markdown(
    """
    <div class="demo-box">
    <strong>Try the portal</strong> — password for all demo users is <code>demo123</code><br>
    Citizen: <code>resident</code> &nbsp;·&nbsp;
    Dealer: <code>dealer</code> &nbsp;·&nbsp;
    Government: <code>govt</code>
    </div>
    """,
    unsafe_allow_html=True,
)

ROLE_OPTIONS = [
    "Citizen / Office",
    "Authorised Dealer",
    "Government Officer",
]
intended = st.session_state.get("intended_role")
default_role = {
    "resident": "Citizen / Office",
    "dealer": "Authorised Dealer",
    "government": "Government Officer",
}.get(intended, "Citizen / Office")

tab_login, tab_register = st.tabs(["Sign in", "Create account"])

with tab_login:
    with st.form("login_form"):
        st.caption("Enter the username given by your office, dealer firm, or municipal cell.")
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign in", type="primary", use_container_width=True)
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
        name = st.text_input("Your name / office / firm name")
        username = st.text_input("Choose a username")
        phone = st.text_input("Mobile number (dealer will call this)")
        role_choice = st.selectbox(
            "I am a",
            ROLE_OPTIONS,
            index=ROLE_OPTIONS.index(default_role),
        )
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Create account", type="primary", use_container_width=True)
    if submitted:
        role_map = {
            "Citizen / Office": "resident",
            "Authorised Dealer": "dealer",
            "Government Officer": "government",
        }
        role = role_map[role_choice]
        account, err = create_user(username, password, role, name, phone)
        if err:
            st.error(err)
        else:
            st.session_state["user"] = account
            go_to_page("Post E-Waste" if role == "resident" else "Live Map")

render_footer()
