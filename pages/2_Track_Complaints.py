"""Track complaints: filter, view timelines, upvote and give feedback."""

from __future__ import annotations

import streamlit as st

from src import services, ui
from src.constants import CATEGORIES, PRIORITIES, STATUS_FLOW

ui.init_page("Track complaints", "🔎")
db = ui.get_db()
user = ui.require_login()
ui.sidebar()

st.title("🔎 Track complaints")

is_staff = user["role"] in {"official", "admin"}

with st.sidebar:
    st.subheader("Filters")
    scope = st.radio(
        "Scope",
        ["My complaints", "All complaints"] if is_staff else ["My complaints"],
        index=0,
    )
    status = st.selectbox("Status", ["All", *STATUS_FLOW])
    category = st.selectbox("Category", ["All", *CATEGORIES])
    priority = st.selectbox("Priority", ["All", *PRIORITIES])
    search = st.text_input("Search text")
    order = st.selectbox("Sort by", ["priority", "newest", "oldest", "upvotes"])

complaints = services.list_complaints(
    db,
    user_id=user["user_id"] if scope == "My complaints" else None,
    status=None if status == "All" else status,
    category=None if category == "All" else category,
    priority=None if priority == "All" else priority,
    search=search.strip() or None,
    order_by=order,
)

st.caption(f"{len(complaints)} complaint(s) found.")
if not complaints:
    st.info("No complaints match the current filters.")

for complaint in complaints:
    overdue = ui.is_overdue(complaint)
    header = f"#{complaint['complaint_id']} · {complaint['title']}"
    if overdue:
        header = "⏰ " + header
    with st.expander(header, expanded=False):
        st.markdown(
            f"{ui.markdown_status(complaint['status'])} &nbsp; "
            f"{ui.markdown_priority(complaint['priority'])} &nbsp; "
            f"`{complaint['category']}` &nbsp; "
            + (":red[**SLA breached**]" if overdue else ""),
            unsafe_allow_html=True,
        )
        st.write(complaint["description"])
        info = st.columns(4)
        info[0].caption(f"Citizen: {complaint.get('citizen') or 'Anonymous'}")
        info[1].caption(f"Department: {complaint.get('department') or 'Unassigned'}")
        info[2].caption(f"Filed: {complaint['created_at']}")
        info[3].caption(f"Due: {complaint.get('due_at') or '—'}")

        if complaint.get("address"):
            st.caption(f"📍 {complaint['address']} ({complaint.get('latitude')}, {complaint.get('longitude')})")

        if complaint.get("predicted_category"):
            st.caption(
                f"AI predicted `{complaint['predicted_category']}` "
                f"({(complaint.get('category_confidence') or 0):.0%}) · "
                f"sentiment {complaint.get('sentiment')}"
            )
        if complaint.get("image_quality"):
            st.caption(f"🖼️ {complaint['image_quality']}")
        if complaint.get("duplicate_of"):
            st.info(f"Flagged as a possible duplicate of complaint #{complaint['duplicate_of']}")

        updates = services.get_updates(db, complaint["complaint_id"])
        if updates:
            st.markdown("**Timeline**")
            for update in updates:
                who = update.get("author") or "system"
                st.markdown(
                    f"- `{update['updated_at']}` — {ui.markdown_status(update['status'])} "
                    f"· {update.get('note') or ''} _({who})_"
                )

        follow_cols = st.columns([1, 1, 2])
        if follow_cols[0].button("👍 Upvote", key=f"up_{complaint['complaint_id']}"):
            services.upvote(db, complaint["complaint_id"])
            st.toast("Thanks for the upvote!")
            st.rerun()

        if complaint["status"] == "Resolved":
            with follow_cols[1]:
                if st.button("⭐ Feedback", key=f"fb_{complaint['complaint_id']}"):
                    st.session_state[f"show_fb_{complaint['complaint_id']}"] = True

        if st.session_state.get(f"show_fb_{complaint['complaint_id']}"):
            with st.form(f"fb_form_{complaint['complaint_id']}"):
                rating = st.slider("Rating", 1, 5, 4)
                comment = st.text_area("Comment", key=f"fb_comment_{complaint['complaint_id']}")
                if st.form_submit_button("Submit feedback"):
                    services.add_feedback(
                        db,
                        complaint["complaint_id"],
                        user_id=user["user_id"],
                        rating=rating,
                        comment=comment,
                    )
                    st.session_state[f"show_fb_{complaint['complaint_id']}"] = False
                    st.success("Feedback recorded. Thank you!")

        existing_feedback = services.get_feedback(db, complaint["complaint_id"])
        if existing_feedback:
            with st.expander("Feedback received"):
                for item in existing_feedback:
                    st.write(f"⭐ {item['rating']}/5 — {item.get('comment') or '(no comment)'} — _{item.get('author') or 'user'}_")
