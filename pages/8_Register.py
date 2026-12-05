"""Dedicated account registration page."""

from __future__ import annotations

import streamlit as st

from src import auth, ui

ui.init_page("Register", "🆕")
db = ui.get_db()
ui.hide_navigation()

st.title("🆕 Create an account")
st.caption("Register to file, track and manage civic complaints.")

if ui.current_user() is not None:
    st.success("You are already signed in.")
    ui.safe_page_link("app.py", "Go to home", "🏠")
    st.stop()

left, right = st.columns([1, 1])
with left:
    with st.form("register_page_form"):
        name = st.text_input("Full name")
        email = st.text_input("E-mail", placeholder="you@example.com")
        phone = st.text_input("Phone (optional)")
        role = st.selectbox("Register as", ["citizen", "official"], index=0)
        password = st.text_input("Password", type="password")
        confirm = st.text_input("Confirm password", type="password")
        created = st.form_submit_button("Create account", type="primary", use_container_width=True)

    if created:
        if password != confirm:
            st.error("Passwords do not match.")
        else:
            try:
                auth.register(db, name, email, password, phone, role)
                st.success("Account created. You can now sign in.")
            except ValueError as exc:
                st.error(str(exc))

    st.page_link("pages/7_Login.py", label="Already have an account? Sign in", icon="🔐")

with right:
    st.markdown(
        "### Before you register\n"
        "- Use a valid e-mail address.\n"
        "- Password must be at least 6 characters.\n"
        "- Citizens can file and track complaints.\n"
        "- Officials can action complaints after sign-in."
    )
