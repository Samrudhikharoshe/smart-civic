"""Smart Civic - home page, sign in and registration.

Run with::

    streamlit run app.py
"""

from __future__ import annotations

import streamlit as st

from src import auth, config, ui

ui.init_page("Home", "🏛️")

db = ui.get_db()
ui.sidebar()

st.title("🏛️ AI-powered Smart Complaint & Civic Issue Management")
st.caption(
    f"{config.SETTINGS.app_name} · report civic problems, let AI classify and route "
    "them, and track resolution to closure."
)

if "user" not in st.session_state:
    st.session_state.user = None

# --------------------------------------------------------------------------- #
# Authentication
# --------------------------------------------------------------------------- #
if st.session_state.user is None:
    left, right = st.columns([1.2, 1])

    with left:
        sign_in_tab, register_tab = st.tabs(["🔐 Sign in", "🆕 Register"])

        with sign_in_tab:
            with st.form("sign_in_form"):
                email = st.text_input("E-mail", placeholder="you@example.com")
                password = st.text_input("Password", type="password")
                submitted = st.form_submit_button("Sign in", use_container_width=True)
            if submitted:
                user = auth.authenticate(db, email, password)
                if user:
                    st.session_state.user = user
                    st.success(f"Welcome back, {user['name']}!")
                    st.rerun()
                else:
                    st.error("Invalid e-mail or password.")

            with st.expander("Demo accounts"):
                st.markdown(
                    "- **Admin** — `admin@smartcivic.gov` / `Admin@123`\n"
                    "- **Official** — `official@smartcivic.gov` / `Official@123`\n"
                    "- **Citizen** — `citizen@smartcivic.gov` / `Citizen@123`"
                )

        with register_tab:
            with st.form("register_form"):
                name = st.text_input("Full name")
                new_email = st.text_input("E-mail", key="reg_email")
                phone = st.text_input("Phone (optional)")
                role = st.selectbox("Register as", ["citizen", "official"], index=0)
                new_password = st.text_input("Password", type="password", key="reg_pw")
                confirm = st.text_input("Confirm password", type="password")
                created = st.form_submit_button("Create account", use_container_width=True)
            if created:
                if new_password != confirm:
                    st.error("Passwords do not match.")
                else:
                    try:
                        auth.register(db, name, new_email, new_password, phone, role)
                        st.success("Account created. You can sign in now.")
                    except ValueError as exc:
                        st.error(str(exc))

    with right:
        st.markdown(
            """
            <div class="sc-card">
            <h4>What the system does</h4>
            <ul>
              <li><b>AI classification</b> — automatically detects the issue category
                  (potholes, garbage, water, safety, ...).</li>
              <li><b>Smart priority</b> — scores urgency from wording, sentiment and
                  community attention, then sets an SLA.</li>
              <li><b>Duplicate detection</b> — flags reports that match existing issues
                  nearby.</li>
              <li><b>Image checks</b> — uses OpenCV to flag blurry or dark photos.</li>
              <li><b>Geolocation</b> — pin complaints on a live city map.</li>
              <li><b>Analytics</b> — dashboards, exports and printable reports.</li>
            </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.info(f"Database backend: **{db.label}**")

else:
    # ----------------------------------------------------------------------- #
    # Signed-in home
    # ----------------------------------------------------------------------- #
    user = st.session_state.user
    st.success(f"Signed in as **{user['name']}** ({user['role']}).")
    st.markdown("#### Quick actions")
    action_cols = st.columns(4)
    with action_cols[0]:
        ui.safe_page_link("pages/1_File_Complaint.py", "File a complaint", "📝")
    with action_cols[1]:
        ui.safe_page_link("pages/2_Track_Complaints.py", "Track complaints", "🔎")
    with action_cols[2]:
        ui.safe_page_link("pages/3_Dashboard.py", "Analytics dashboard", "📊")
    with action_cols[3]:
        ui.safe_page_link("pages/5_City_Map.py", "City map", "🗺️")

    if user["role"] in {"official", "admin"}:
        ui.safe_page_link("pages/4_Admin_Console.py", "Open the admin console", "🛠️")

    st.divider()
    from src import classifier, deep_model, image_analysis
    from src import services

    own = services.list_complaints(db, user_id=user["user_id"], order_by="newest")
    city_stats = services.dashboard_stats(db)
    stats_cols = st.columns(4)
    stats_cols[0].metric("Your complaints", len(own))
    stats_cols[1].metric(
        "Your open", sum(1 for c in own if c["status"] in {"Submitted", "Acknowledged", "In Progress"})
    )
    stats_cols[2].metric("Your resolved", sum(1 for c in own if c["status"] == "Resolved"))
    stats_cols[3].metric("Open city-wide", city_stats["open"])

    with st.expander("System / AI status", expanded=False):
        from src import config as _config

        st.write(
            {
                "database": db.label,
                "sklearn model trained": classifier.is_trained(),
                "pytorch available": deep_model.torch_available(),
                "pytorch model trained": deep_model.model_exists(),
                "opencv available": image_analysis.cv2_available(),
                "geocoder": _config.SETTINGS.geocoder,
                "dataset": str(_config.DATASET_PATH),
            }
        )
