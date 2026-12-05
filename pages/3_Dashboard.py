"""Analytics dashboard for citizens, officials and administrators."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src import services, ui

ui.init_page("Dashboard", "📊")
db = ui.get_db()
user = ui.require_login()
ui.sidebar()

st.title("📊 Civic analytics dashboard")
st.caption("Live overview of complaints, workload and service-level performance.")

stats = services.dashboard_stats(db)
ui.metric_row(stats)

rating = stats.get("avg_rating")
extra_cols = st.columns(4)
extra_cols[0].metric("Registered users", stats["users"])
extra_cols[1].metric("Avg. citizen rating", f"{rating:.2f} / 5" if rating else "—")
extra_cols[2].metric("Categories", len(stats["by_category"]))
extra_cols[3].metric("Critical open", stats["by_priority"].get("Critical", 0))

st.divider()

trend_tab, category_tab, priority_tab, status_tab = st.tabs(
    ["📈 Trend", "🗂️ By category", "🚦 By priority", "🔄 By status"]
)

with trend_tab:
    if stats["trend"]:
        trend_df = (
            pd.DataFrame(
                sorted(stats["trend"].items()), columns=["date", "complaints"]
            )
            .set_index("date")
        )
        st.line_chart(trend_df, height=320)
        st.caption("Complaints received per day (all time).")
    else:
        st.info("No data yet.")

with category_tab:
    if stats["by_category"]:
        category_df = pd.DataFrame(
            sorted(stats["by_category"].items(), key=lambda x: x[1], reverse=True),
            columns=["category", "complaints"],
        ).set_index("category")
        st.bar_chart(category_df, height=380)
    else:
        st.info("No data yet.")

with priority_tab:
    if stats["by_priority"]:
        priority_df = pd.DataFrame(
            sorted(
                stats["by_priority"].items(),
                key=lambda x: {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}.get(x[0], 4),
            ),
            columns=["priority", "complaints"],
        ).set_index("priority")
        st.bar_chart(priority_df, height=320)
    else:
        st.info("No data yet.")

with status_tab:
    if stats["by_status"]:
        status_df = pd.DataFrame(
            sorted(stats["by_status"].items(), key=lambda x: x[1], reverse=True),
            columns=["status", "complaints"],
        ).set_index("status")
        st.bar_chart(status_df, height=320)
    else:
        st.info("No data yet.")

st.divider()
left, right = st.columns([1.4, 1])

with left:
    st.subheader("🕒 Most urgent open complaints")
    urgent = services.list_complaints(db, only_open=True, order_by="priority", limit=10)
    if urgent:
        table = pd.DataFrame(
            [
                {
                    "id": c["complaint_id"],
                    "title": c["title"],
                    "category": c["category"],
                    "priority": c["priority"],
                    "score": c["priority_score"],
                    "status": c["status"],
                    "due": c.get("due_at"),
                }
                for c in urgent
            ]
        )
        st.dataframe(table, use_container_width=True, hide_index=True)
    else:
        st.success("No open complaints — great job!")

with right:
    st.subheader("⏰ SLA breaches")
    overdue = services.overdue_complaints(db, limit=10)
    if overdue:
        for complaint in overdue:
            st.markdown(
                f"- #{complaint['complaint_id']} · {complaint['title']} "
                f"({ui.markdown_status(complaint['status'])}, due {complaint['due_at']})",
                unsafe_allow_html=True,
            )
    else:
        st.success("No SLA breaches.")
