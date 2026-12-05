"""Administrator / official console: manage complaints and users."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src import auth, services, ui
from src.constants import CATEGORIES, PRIORITIES, STATUS_FLOW

ui.init_page("Admin console", "🛠️")
db = ui.get_db()
user = ui.require_login(roles=["official", "admin"])
ui.sidebar()

st.title("🛠️ Municipal officer console")
st.caption(f"Signed in as {user['name']} ({user['role']}).")

manage_tab, table_tab, overdue_tab, users_tab, departments_tab = st.tabs(
    ["✏️ Manage complaint", "📋 All complaints", "⏰ SLA / overdue", "👥 Users", "🏢 Departments"]
)

# --------------------------------------------------------------------------- #
with manage_tab:
    open_complaints = services.list_complaints(db, only_open=True, order_by="priority", limit=200)
    if not open_complaints:
        st.success("There are no open complaints to action.")
    else:
        options = {
            f"#{c['complaint_id']} · {c['title']} [{c['priority']}]": c for c in open_complaints
        }
        selected_label = st.selectbox("Select a complaint", list(options.keys()))
        complaint = options[selected_label]
        full = services.get_complaint(db, complaint["complaint_id"])

        st.markdown(
            f"{ui.markdown_status(full['status'])} &nbsp; {ui.markdown_priority(full['priority'])} "
            f"&nbsp; `{full['category']}`",
            unsafe_allow_html=True,
        )
        st.write(full["description"])
        detail_cols = st.columns(3)
        detail_cols[0].caption(f"Citizen: {full.get('citizen') or 'Anonymous'}")
        detail_cols[1].caption(f"Department: {full.get('department') or 'Unassigned'}")
        detail_cols[2].caption(f"Filed: {full['created_at']} · Due: {full.get('due_at') or '—'}")
        if full.get("address"):
            st.caption(f"📍 {full['address']}")
        if full.get("image_path"):
            st.image(full["image_path"], caption="Attached evidence", width=320)

        with st.form("status_form"):
            new_status = st.selectbox(
                "New status", STATUS_FLOW, index=STATUS_FLOW.index(full["status"])
            )
            priority = st.selectbox(
                "Priority", PRIORITIES, index=PRIORITIES.index(full["priority"])
            )
            department_options = db.query("SELECT dept_id, name FROM departments ORDER BY name")
            dept_names = [d["name"] for d in department_options]
            current_dept = full.get("department") or dept_names[0]
            dept_index = dept_names.index(current_dept) if current_dept in dept_names else 0
            department = st.selectbox("Assign department", dept_names, index=dept_index)
            note = st.text_area("Update note")
            resolution_note = st.text_area("Resolution note (when resolving)")
            saved = st.form_submit_button("Save changes", type="primary")

        if saved:
            dept_id = next(
                (d["dept_id"] for d in department_options if d["name"] == department), None
            )
            db.update(
                "complaints",
                {"priority": priority, "department_id": dept_id, "updated_at": services.now()},
                f"complaint_id = {db.placeholder}",
                (complaint["complaint_id"],),
            )
            services.update_status(
                db,
                complaint["complaint_id"],
                new_status,
                note=note or None,
                updated_by=user["user_id"],
                resolution_note=resolution_note or None,
            )
            st.success("Complaint updated.")
            st.rerun()

        with st.expander("Full timeline"):
            for update in services.get_updates(db, complaint["complaint_id"]):
                st.markdown(
                    f"- `{update['updated_at']}` — {update['status']} · "
                    f"{update.get('note') or ''} _({update.get('author') or 'system'})_"
                )

# --------------------------------------------------------------------------- #
with table_tab:
    filter_cols = st.columns(4)
    f_status = filter_cols[0].selectbox("Status", ["All", *STATUS_FLOW])
    f_category = filter_cols[1].selectbox("Category", ["All", *CATEGORIES])
    f_priority = filter_cols[2].selectbox("Priority", ["All", *PRIORITIES])
    f_search = filter_cols[3].text_input("Search")

    rows = services.list_complaints(
        db,
        status=None if f_status == "All" else f_status,
        category=None if f_category == "All" else f_category,
        priority=None if f_priority == "All" else f_priority,
        search=f_search.strip() or None,
        order_by="newest",
    )
    if rows:
        frame = pd.DataFrame(rows)[
            [
                "complaint_id", "title", "category", "priority", "status",
                "department", "citizen", "created_at", "due_at", "upvotes",
            ]
        ]
        st.dataframe(frame, use_container_width=True, hide_index=True)
        st.download_button(
            "⬇️ Download as CSV",
            frame.to_csv(index=False).encode("utf-8"),
            file_name="complaints.csv",
            mime="text/csv",
        )
    else:
        st.info("No complaints match the filters.")

# --------------------------------------------------------------------------- #
with overdue_tab:
    overdue = services.overdue_complaints(db, limit=200)
    if overdue:
        frame = pd.DataFrame(overdue)[
            ["complaint_id", "title", "category", "priority", "status", "due_at", "department"]
        ]
        st.dataframe(frame, use_container_width=True, hide_index=True)
    else:
        st.success("No complaints have breached their SLA.")

# --------------------------------------------------------------------------- #
with users_tab:
    if user["role"] != "admin":
        st.info("Only administrators can view user accounts.")
    else:
        users = auth.list_users(db)
        if users:
            frame = pd.DataFrame(users)[["user_id", "name", "email", "phone", "role", "created_at"]]
            st.dataframe(frame, use_container_width=True, hide_index=True)
        else:
            st.info("No users found.")

# --------------------------------------------------------------------------- #
with departments_tab:
    departments = db.query(
        "SELECT d.dept_id, d.name, d.category, d.head, d.email, "
        "COUNT(c.complaint_id) AS open_complaints "
        "FROM departments d LEFT JOIN complaints c "
        "ON c.department_id = d.dept_id AND c.status NOT IN ('Resolved', 'Rejected', 'Closed') "
        "GROUP BY d.dept_id, d.name, d.category, d.head, d.email ORDER BY d.name"
    )
    if departments:
        st.dataframe(pd.DataFrame(departments), use_container_width=True, hide_index=True)
    else:
        st.info("No departments configured.")
