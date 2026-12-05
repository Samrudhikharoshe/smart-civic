"""File a new civic complaint - with live AI analysis."""

from __future__ import annotations

import streamlit as st

from src import config, image_analysis, services, ui
from src.ai_engine import analyse_complaint
from src.constants import CATEGORIES

ui.init_page("File a complaint", "📝")
db = ui.get_db()
user = ui.require_login()
ui.sidebar()

st.title("📝 File a civic complaint")
st.caption("Describe the issue. The AI will classify it, score its urgency and look for duplicates.")

AI_DECIDE = "Let AI decide"

left, right = st.columns([1.15, 1])

with left:
    title = st.text_input("Complaint title", placeholder="e.g. Large pothole on MG Road")
    description = st.text_area(
        "Describe the problem",
        height=170,
        placeholder="Explain what is wrong, since when, and how it affects people...",
    )
    category_choice = st.selectbox(
        "Category",
        [AI_DECIDE, *CATEGORIES],
        help="Leave it as 'Let AI decide' to let the classifier choose.",
    )
    address = st.text_input(
        "Address / landmark", placeholder=f"e.g. MG Road, {config.SETTINGS.default_city}"
    )

    loc_cols = st.columns(2)
    latitude = loc_cols[0].number_input(
        "Latitude", value=float(config.SETTINGS.default_lat), format="%.6f"
    )
    longitude = loc_cols[1].number_input(
        "Longitude", value=float(config.SETTINGS.default_lon), format="%.6f"
    )

    if config.SETTINGS.geocoder == "nominatim" and st.button("🌐 Look up coordinates from address"):
        from src import geo

        found = geo.geocode(address)
        if found:
            st.session_state["geo_hint"] = found
            st.success(f"Found coordinates: {found[0]:.5f}, {found[1]:.5f} (re-run to apply)")
        else:
            st.warning("Could not resolve this address; please enter coordinates manually.")

    uploaded = st.file_uploader("Photo evidence (optional)", type=["jpg", "jpeg", "png"])

    analyse_clicked = st.button("🔍 Analyse with AI", type="primary", use_container_width=True)

if analyse_clicked:
    if not title.strip() or not description.strip():
        st.error("Please provide at least a title and a description.")
    else:
        image_path = None
        if uploaded is not None:
            saved = image_analysis.save_upload(uploaded.getvalue(), uploaded.name)
            image_path = str(saved)
        selected_category = "Others" if category_choice == AI_DECIDE else category_choice
        analysis = analyse_complaint(
            db,
            title=title,
            description=description,
            selected_category=selected_category,
            latitude=latitude,
            longitude=longitude,
            image_path=image_path,
        )
        st.session_state["pending_complaint"] = {
            "title": title.strip(),
            "description": description.strip(),
            "category": analysis.effective_category,
            "selected_category": selected_category,
            "address": address.strip() or None,
            "latitude": float(latitude),
            "longitude": float(longitude),
            "image_path": image_path,
            "analysis": analysis,
        }

with right:
    pending = st.session_state.get("pending_complaint")
    if not pending:
        st.info("Fill the form and press **Analyse with AI** to see the analysis here.")
    else:
        analysis = pending["analysis"]
        st.subheader("🤖 AI analysis")

        st.markdown(
            f"**Predicted category:** `{analysis.predicted_category}` "
            f"(confidence **{analysis.category_confidence:.0%}**, _{analysis.category_source}_)"
        )
        st.markdown(f"**Routed category:** `{analysis.effective_category}`")
        st.markdown(f"**Sentiment:** {ui.sentiment_label(analysis.sentiment, analysis.sentiment_score)}")
        st.markdown(
            f"**Priority:** {ui.markdown_priority(analysis.priority)} "
            f"(score **{analysis.priority_score:.1f}/100**, SLA "
            f"**{services._sla(analysis.priority)} h**)"
        )

        with st.expander("Why this priority?", expanded=True):
            for reason in analysis.priority_reasons:
                st.write(f"- {reason}")

        if analysis.keywords:
            st.caption("Key terms: " + ", ".join(f"`{word}`" for word in analysis.keywords))

        if analysis.image_metrics:
            metrics = analysis.image_metrics
            st.markdown("**Image check**")
            st.caption(image_analysis.summarize(metrics))
            if metrics.get("available"):
                img_cols = st.columns(3)
                img_cols[0].metric("Sharpness", f"{metrics.get('sharpness', 0):.0f}")
                img_cols[1].metric("Brightness", f"{metrics.get('brightness', 0):.0f}")
                img_cols[2].metric("Quality", f"{metrics.get('score', 0)}/100")

        if analysis.duplicates:
            st.warning("Possible duplicate complaints found:")
            for dup in analysis.duplicates:
                distance = dup["distance_km"]
                st.write(
                    f"- #{dup['complaint_id']} · {dup['title']} "
                    f"(similarity {dup['similarity']:.2f}"
                    + (f", {distance} km away)" if distance is not None else ")")
                )

        if st.button("✅ Submit complaint", type="primary", use_container_width=True):
            complaint_id = services.create_complaint(
                db,
                user_id=user["user_id"],
                title=pending["title"],
                description=pending["description"],
                category=pending["category"],
                analysis=pending["analysis"],
                latitude=pending["latitude"],
                longitude=pending["longitude"],
                address=pending["address"],
            )
            st.session_state.pop("pending_complaint", None)
            st.success(f"Complaint registered successfully — tracking id **#{complaint_id}**.")
            ui.safe_page_link("pages/2_Track_Complaints.py", "Go to my complaints →")
