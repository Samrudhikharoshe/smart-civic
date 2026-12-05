"""Headless smoke tests: every Streamlit page must render without errors.

Uses ``streamlit.testing.v1.AppTest`` so the whole UI is exercised the same way
a browser would, without starting a server.
"""

from pathlib import Path

import pytest

from src import bootstrap
from src.database import get_database

pytest.importorskip("streamlit.testing.v1")
from streamlit.testing.v1 import AppTest  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

PAGES = [
    "app.py",
    "pages/1_File_Complaint.py",
    "pages/2_Track_Complaints.py",
    "pages/3_Dashboard.py",
    "pages/4_Admin_Console.py",
    "pages/5_City_Map.py",
    "pages/6_Reports.py",
]


@pytest.fixture(scope="module")
def admin_user():
    db = bootstrap.ensure_database(get_database(), seed_demo=True)
    user = db.query_one("SELECT * FROM users WHERE role = 'admin' ORDER BY user_id LIMIT 1")
    assert user is not None, "an admin account must exist after bootstrap"
    return dict(user)


def _run(path: str, user: dict | None, timeout: float = 120):
    app = AppTest.from_file(str(ROOT / path), default_timeout=timeout)
    if user is not None:
        app.session_state["user"] = user
    app.run()
    return app


def test_home_renders(admin_user):
    assert not _run("app.py", None).exception


def test_home_renders_signed_in(admin_user):
    assert not _run("app.py", admin_user).exception


@pytest.mark.parametrize("path", PAGES[1:])
def test_page_renders(path, admin_user):
    app = _run(path, admin_user)
    assert not app.exception, f"{path} raised: {app.exception}"


def _button(app, label):
    matches = [button for button in app.button if label.lower() in button.label.lower()]
    assert matches, f"button containing {label!r} not found"
    return matches[0]


def test_summary_pdf_generation(admin_user):
    app = _run("pages/6_Reports.py", admin_user)
    _button(app, "Generate PDF report").click().run()
    assert not app.exception, f"PDF generation raised: {app.exception}"


def test_file_complaint_flow(admin_user):
    app = _run("pages/1_File_Complaint.py", admin_user)
    app.text_input[0].set_value("Broken street light near the park")
    app.text_area[0].set_value(
        "The street light has not been working for a week and it is very dark and unsafe at night."
    )
    _button(app, "Analyse").click().run()
    assert not app.exception, f"analysis raised: {app.exception}"
    assert "pending_complaint" in app.session_state

    _button(app, "Submit complaint").click().run()
    assert not app.exception, f"submission raised: {app.exception}"

