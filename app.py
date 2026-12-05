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
    st.markdown("#### Welcome")
    auth_cols = st.columns(2)
    with auth_cols[0]:
        ui.safe_page_link("pages/7_Login.py", "Sign in", "🔐")
    with auth_cols[1]:
        ui.safe_page_link("pages/8_Register.py", "Create account", "🆕")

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
