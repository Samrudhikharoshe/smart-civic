"""Reports: downloadable CSV data and printable PDF summaries."""

from __future__ import annotations

from datetime import datetime

import pandas as pd
import streamlit as st

from src import config, services, ui

ui.init_page("Reports", "🧾")
db = ui.get_db()
user = ui.require_login()
ui.sidebar()

st.title("🧾 Reports & exports")
st.caption("Download the raw data or generate a printable PDF report for the municipal office.")

stats = services.dashboard_stats(db)
ui.metric_row(stats)

st.divider()
period_tab, complaint_tab = st.tabs(["📊 Summary report", "📄 Single complaint"])

# --------------------------------------------------------------------------- #
def _safe(text: object) -> str:
    """Coerce text to latin-1 for the PDF core fonts."""
    return str(text).encode("latin-1", "replace").decode("latin-1")


def _line(pdf, text: str, height: float = 6) -> None:
    """Write a full-width line starting at the left margin."""
    pdf.set_x(pdf.l_margin)
    pdf.multi_cell(0, height, _safe(text))


def _build_summary_pdf(stats: dict, complaints: list[dict]) -> bytes:
    from fpdf import FPDF

    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 16)
    _line(pdf, f"{config.SETTINGS.app_name} - Civic Complaints Report", 10)
    pdf.set_font("Helvetica", "", 9)
    _line(pdf, f"Generated: {datetime.now():%Y-%m-%d %H:%M}")
    pdf.ln(3)

    pdf.set_font("Helvetica", "B", 12)
    _line(pdf, "Executive summary", 8)
    pdf.set_font("Helvetica", "", 10)
    resolution = stats.get("avg_resolution_hours")
    summary_lines = [
        f"Total complaints: {stats['total']}",
        f"Open complaints: {stats['open']}",
        f"Resolved complaints: {stats['resolved']}",
        f"SLA breaches: {stats['sla_breaches']}",
        f"Average resolution time: {resolution} hours" if resolution else "Average resolution time: n/a",
        f"Average citizen rating: {stats.get('avg_rating') or 'n/a'}",
        f"Registered users: {stats['users']}",
    ]
    for line in summary_lines:
        _line(pdf, "- " + line)
    pdf.ln(3)

    pdf.set_font("Helvetica", "B", 12)
    _line(pdf, "Complaints by category", 8)
    pdf.set_font("Helvetica", "", 10)
    for category, count in sorted(stats["by_category"].items(), key=lambda x: -x[1]):
        _line(pdf, f"- {category}: {count}")
    pdf.ln(3)

    pdf.set_font("Helvetica", "B", 12)
    _line(pdf, "Complaint register", 8)
    pdf.set_font("Helvetica", "B", 8)
    headers = ("ID", "Title", "Category", "Priority", "Status", "Filed")
    widths = (12, 62, 38, 20, 24, 26)
    pdf.set_x(pdf.l_margin)
    for header, width in zip(headers, widths):
        pdf.cell(width, 6, header, border=1)
    pdf.ln(6)
    pdf.set_font("Helvetica", "", 8)
    for complaint in complaints[:120]:
        row = (
            str(complaint["complaint_id"]),
            str(complaint["title"])[:42],
            str(complaint["category"])[:24],
            str(complaint["priority"]),
            str(complaint["status"])[:14],
            str(complaint["created_at"])[:16],
        )
        pdf.set_x(pdf.l_margin)
        for value, width in zip(row, widths):
            pdf.cell(width, 6, _safe(value), border=1)
        pdf.ln(6)

    return bytes(pdf.output())


with period_tab:
    all_complaints = services.list_complaints(db, order_by="newest")
    st.write(f"**{len(all_complaints)}** complaints in the register.")

    if all_complaints:
        frame = pd.DataFrame(all_complaints)
        display_columns = [
            "complaint_id", "title", "category", "predicted_category", "priority",
            "priority_score", "sentiment", "status", "department", "citizen",
            "address", "latitude", "longitude", "upvotes", "created_at", "due_at", "resolved_at",
        ]
        display_columns = [c for c in display_columns if c in frame.columns]
        st.dataframe(frame[display_columns], use_container_width=True, hide_index=True)

        download_cols = st.columns(2)
        download_cols[0].download_button(
            "⬇️ Download CSV",
            frame.to_csv(index=False).encode("utf-8"),
            file_name=f"civic_complaints_{datetime.now():%Y%m%d}.csv",
            mime="text/csv",
            use_container_width=True,
        )
        if download_cols[1].button("🧾 Generate PDF report", use_container_width=True):
            pdf_bytes = _build_summary_pdf(stats, all_complaints)
            st.download_button(
                "⬇️ Save PDF",
                pdf_bytes,
                file_name=f"civic_report_{datetime.now():%Y%m%d}.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
    else:
        st.info("No complaints to report yet.")

# --------------------------------------------------------------------------- #
with complaint_tab:
    complaints = services.list_complaints(db, order_by="newest", limit=500)
    if not complaints:
        st.info("No complaints available.")
    else:
        labels = {
            f"#{c['complaint_id']} · {c['title']}": c["complaint_id"] for c in complaints
        }
        selected = st.selectbox("Select complaint", list(labels.keys()))
        complaint = services.get_complaint(db, labels[selected])
        st.write(complaint["description"])
        st.json(
            {
                key: complaint.get(key)
                for key in (
                    "complaint_id", "category", "predicted_category", "category_confidence",
                    "priority", "priority_score", "sentiment", "sentiment_score", "status",
                    "department", "citizen", "address", "latitude", "longitude",
                    "created_at", "due_at", "resolved_at", "resolution_note",
                )
            }
        )

        def _single_pdf(item: dict) -> bytes:
            from fpdf import FPDF

            pdf = FPDF(unit="mm", format="A4")
            pdf.set_auto_page_break(auto=True, margin=15)
            pdf.add_page()
            pdf.set_font("Helvetica", "B", 15)
            _line(pdf, f"Complaint #{item['complaint_id']}", 10)
            pdf.set_font("Helvetica", "", 10)
            for key in (
                "title", "category", "predicted_category", "priority", "priority_score",
                "sentiment", "status", "department", "citizen", "address",
                "created_at", "due_at", "resolved_at", "resolution_note",
            ):
                _line(pdf, f"{key.replace('_', ' ').title()}: {item.get(key)}")
            pdf.ln(2)
            pdf.set_font("Helvetica", "B", 11)
            _line(pdf, "Description", 7)
            pdf.set_font("Helvetica", "", 10)
            _line(pdf, item.get("description") or "")
            pdf.ln(2)
            pdf.set_font("Helvetica", "B", 11)
            _line(pdf, "Timeline", 7)
            pdf.set_font("Helvetica", "", 9)
            for update in services.get_updates(db, item["complaint_id"]):
                _line(
                    pdf,
                    f"{update['updated_at']} - {update['status']}: {update.get('note') or ''}",
                    5,
                )
            return bytes(pdf.output())

        st.download_button(
            "⬇️ Download complaint PDF",
            _single_pdf(complaint),
            file_name=f"complaint_{complaint['complaint_id']}.pdf",
            mime="application/pdf",
        )
