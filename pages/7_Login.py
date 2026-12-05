"""Dedicated sign-in page."""

from __future__ import annotations

import streamlit as st

from src import auth, ui

ui.init_page("Login", "🔐")
db = ui.get_db()
ui.hide_navigation()

st.title("🔐 Sign in")
st.caption("Sign in to report and track civic issues.")

if ui.current_user() is not None:
    st.success("You are already signed in.")
    ui.safe_page_link("app.py", "Go to home", "🏠")
    st.stop()

left, right = st.columns([1, 1])
with left:
    with st.form("login_page_form"):
        email = st.text_input("E-mail", placeholder="you@example.com")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign in", type="primary", use_container_width=True)

    if submitted:
        user = auth.authenticate(db, email, password)
        if user:
            st.session_state.user = user
            st.success(f"Welcome back, {user['name']}!")
            st.switch_page("app.py")
        else:
            st.error("Invalid e-mail or password.")

    st.page_link("pages/8_Register.py", label="Create a new account", icon="🆕")

with right:
    with st.expander("Demo accounts"):
        st.markdown(
            "- **Admin** — `admin@smartcivic.gov` / `Admin@123`\n"
            "- **Official** — `official@smartcivic.gov` / `Official@123`\n"
            "- **Citizen** — `citizen@smartcivic.gov` / `Citizen@123`"
        )
