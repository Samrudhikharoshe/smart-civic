"""Shared Streamlit helpers: page setup, auth, styling and small widgets."""

from __future__ import annotations

from typing import Any, Iterable

import streamlit as st

from . import bootstrap, config
from .constants import OPEN_STATUSES
from .database import Database, get_database
from .priority import priority_rank

PRIORITY_COLORS = {
    "Critical": "red",
    "High": "orange",
    "Medium": "blue",
    "Low": "green",
}

STATUS_COLORS = {
    "Submitted": "gray",
    "Acknowledged": "blue",
    "In Progress": "orange",
    "Resolved": "green",
    "Rejected": "red",
    "Closed": "gray",
}

SENTIMENT_ICONS = {"Positive": "🙂", "Neutral": "😐", "Negative": "🙁"}


# --------------------------------------------------------------------------- #
# Page / database
# --------------------------------------------------------------------------- #
def init_page(
    title: str,
    icon: str = "🏛️",
    layout: str = "wide",
    initial_sidebar_state: str = "auto",
) -> None:
    st.set_page_config(
        page_title=f"{title} · {config.SETTINGS.app_name}",
        page_icon=icon,
        layout=layout,
        initial_sidebar_state=initial_sidebar_state,
    )
    _inject_css()


def _inject_css() -> None:
    st.markdown(
        """
        <style>
        .block-container {padding-top: 2.2rem;}
        .sc-card {
            border: 1px solid rgba(128,128,128,0.25);
            border-radius: 12px;
            padding: 14px 16px;
            margin-bottom: 10px;
            background: rgba(128,128,128,0.06);
        }
        .sc-badge {
            display: inline-block;
            padding: 2px 10px;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 600;
            margin-right: 6px;
        }
        .sc-muted {color: #8a8f98; font-size: 0.82rem;}

        /* ------------------------------------------------------------------ */
        /*  Mobile / small-screen layout                                       */
        /* ------------------------------------------------------------------ */
        @media (max-width: 640px) {
            html, body, [data-testid="stAppViewContainer"] {
                overflow-x: hidden;
                -webkit-text-size-adjust: 100%;
            }
            .block-container {
                width: 100% !important;
                max-width: 100% !important;
                padding: 0.75rem 0.65rem 5rem 0.65rem;
            }

            h1 {font-size: 1.55rem !important; line-height: 1.25;}
            h2 {font-size: 1.3rem !important;}
            h3 {font-size: 1.1rem !important;}

            /* Let column rows wrap */
            div[data-testid="stHorizontalBlock"] {
                flex-wrap: wrap !important;
                gap: 0.5rem !important;
            }

            /* Forms and content panes: stack to full width on phones */
            div[data-testid="column"],
            div[data-testid="stColumn"] {
                flex: 1 1 100% !important;
                min-width: 100% !important;
                width: 100% !important;
            }

            /* Metric strips stay 2-up so summary cards stay compact */
            div[data-testid="stHorizontalBlock"]:has(div[data-testid="stMetric"])
                > div[data-testid="column"],
            div[data-testid="stHorizontalBlock"]:has(div[data-testid="stMetric"])
                > div[data-testid="stColumn"] {
                flex: 1 1 45% !important;
                min-width: 140px !important;
                width: auto !important;
            }
            div[data-testid="stMetricLabel"] {font-size: 0.8rem;}

            /* Comfortable touch targets */
            .stButton > button,
            .stDownloadButton > button,
            div[data-testid="stFormSubmitButton"] > button {
                width: 100%;
                min-height: 2.9rem;
                font-size: 1rem;
            }
            .stTextInput input,
            .stNumberInput input,
            .stTextArea textarea,
            div[data-baseweb="select"] > div {
                font-size: 1rem;
                min-height: 2.6rem;
            }

            div[data-testid="stMetricValue"] {font-size: 1.25rem;}

            /* Keep tabs usable by allowing horizontal scroll */
            div[data-testid="stTabs"] div[role="tablist"] {
                overflow-x: auto;
                flex-wrap: nowrap;
            }
            div[data-testid="stTabs"] button[role="tab"] {white-space: nowrap;}

            /* Full-bleed sidebar on phones */
            section[data-testid="stSidebar"] {
                width: 85vw !important;
                min-width: 260px !important;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.cache_resource(show_spinner="Preparing the civic database...")
def get_db() -> Database:
    db = get_database()
    bootstrap.ensure_database(db)
    return db


# --------------------------------------------------------------------------- #
# Authentication helpers
# --------------------------------------------------------------------------- #
def current_user() -> dict[str, Any] | None:
    return st.session_state.get("user")


def require_login(roles: Iterable[str] | None = None) -> dict[str, Any]:
    """Stop the page unless a user (optionally with a role) is signed in."""
    user = current_user()
    if user is None:
        st.warning("Please sign in from the home page to continue.")
        st.stop()
    if roles is not None and user["role"] not in set(roles):
        st.error(f"Your role ({user['role']}) cannot access this page.")
        st.stop()
    return user


def sign_out() -> None:
    st.session_state.pop("user", None)
    st.rerun()


def sidebar() -> None:
    user = current_user()
    with st.sidebar:
        st.markdown(f"### 🏛️ {config.SETTINGS.app_name}")
        st.caption(config.SETTINGS.app_tagline)
        if user:
            st.markdown(
                f"**{user['name']}**  \n"
                f"<span class='sc-badge' style='background:#1f6feb22;color:#1f6feb'>"
                f"{user['role'].title()}</span>  \n"
                f"<span class='sc-muted'>{user['email']}</span>",
                unsafe_allow_html=True,
            )
            if st.button("Sign out", use_container_width=True):
                sign_out()
        else:
            st.info("Not signed in.")
        st.divider()
        if st.button("Reload database connection", use_container_width=True):
            st.cache_resource.clear()
            st.rerun()


# --------------------------------------------------------------------------- #
# Formatting / badges
# --------------------------------------------------------------------------- #
def markdown_priority(priority: str) -> str:
    color = PRIORITY_COLORS.get(priority, "gray")
    return f":{color}[**{priority}**]"


def markdown_status(status: str) -> str:
    color = STATUS_COLORS.get(status, "gray")
    return f":{color}[{status}]"


def sentiment_label(sentiment: str, score: float | None = None) -> str:
    icon = SENTIMENT_ICONS.get(sentiment, "😐")
    if score is None:
        return f"{icon} {sentiment}"
    return f"{icon} {sentiment} ({score:+.2f})"


def sort_key_priority(priority: str) -> int:
    return -priority_rank(priority)


def is_overdue(complaint: dict[str, Any]) -> bool:
    due = complaint.get("due_at")
    if not due or complaint.get("status") not in OPEN_STATUSES:
        return False
    from .schema import now

    return str(due) < now()


# --------------------------------------------------------------------------- #
# Small widgets
# --------------------------------------------------------------------------- #
def metric_row(stats: dict[str, Any]) -> None:
    cols = st.columns(5)
    cols[0].metric("Total complaints", stats["total"])
    cols[1].metric("Open", stats["open"])
    cols[2].metric("Resolved", stats["resolved"])
    cols[3].metric("SLA breaches", stats["sla_breaches"])
    avg = stats.get("avg_resolution_hours")
    cols[4].metric("Avg. resolution", f"{avg:.1f} h" if avg else "—")


def complaint_card(complaint: dict[str, Any], expanded: bool = False) -> None:
    header = f"#{complaint['complaint_id']} · {complaint['title']}"
    with st.expander(header, expanded=expanded):
        st.markdown(
            f"{markdown_status(complaint['status'])} &nbsp; "
            f"{markdown_priority(complaint['priority'])} &nbsp; "
            f"`{complaint['category']}`",
            unsafe_allow_html=True,
        )
        st.write(complaint["description"])
        meta_cols = st.columns(3)
        meta_cols[0].caption(f"Reported by: {complaint.get('citizen') or 'Anonymous'}")
        meta_cols[1].caption(f"Department: {complaint.get('department') or 'Unassigned'}")
        meta_cols[2].caption(f"Filed: {complaint.get('created_at')}")
        extra = []
        if complaint.get("address"):
            extra.append(f"📍 {complaint['address']}")
        if complaint.get("latitude") is not None:
            extra.append(f"({complaint['latitude']:.4f}, {complaint['longitude']:.4f})")
        extra.append(f"👍 {complaint.get('upvotes', 0)}")
        if complaint.get("image_quality"):
            extra.append(f"🖼️ {complaint['image_quality']}")
        st.caption(" · ".join(str(item) for item in extra))
        if complaint.get("duplicate_of"):
            st.info(f"Possible duplicate of complaint #{complaint['duplicate_of']}")


def dataframe_columns(rows: list[dict[str, Any]]) -> list[str]:
    if not rows:
        return []
    return list(rows[0].keys())


def safe_page_link(page: str, label: str, icon: str | None = None) -> None:
    """Render a navigation link, falling back to text when unavailable.

    ``st.page_link`` requires the target page to be registered in the running
    multipage app; when a page is executed in isolation (tests, previews) this
    helper degrades to a plain label instead of raising.
    """
    try:
        st.page_link(page, label=label, icon=icon)
    except Exception:  # noqa: BLE001 - fall back to text navigation hint
        st.markdown(f"{icon or ''} **{label}**")


def hide_navigation() -> None:
    """Hide the multipage navigation and sidebar on authentication pages."""
    st.markdown(
        """
        <style>
        section[data-testid="stSidebar"] {
            display: none !important;
        }
        [data-testid="stSidebarCollapsedControl"] {
            display: none !important;
        }
        h1, [data-testid="stCaptionContainer"] {
            text-align: center !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
