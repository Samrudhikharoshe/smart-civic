"""Domain constants shared across the Smart Civic application."""

from __future__ import annotations

APP_ROLES = ("citizen", "official", "admin")

# --------------------------------------------------------------------------- #
# Complaint taxonomy
# --------------------------------------------------------------------------- #
CATEGORIES: tuple[str, ...] = (
    "Roads & Potholes",
    "Street Lighting",
    "Garbage & Sanitation",
    "Water Supply",
    "Drainage & Sewage",
    "Electricity Supply",
    "Traffic & Signals",
    "Public Safety",
    "Parks & Trees",
    "Stray Animals",
    "Noise Pollution",
    "Air Pollution",
    "Encroachment & Construction",
    "Others",
)

# category -> (department name, department e-mail, department head)
DEPARTMENTS: dict[str, tuple[str, str, str]] = {
    "Roads & Potholes": (
        "Public Works Department",
        "pwd@smartcivic.gov",
        "Er. R. Sharma",
    ),
    "Street Lighting": (
        "Electricity Department",
        "lighting@smartcivic.gov",
        "Er. S. Iyer",
    ),
    "Garbage & Sanitation": (
        "Sanitation Department",
        "sanitation@smartcivic.gov",
        "Dr. M. Banerjee",
    ),
    "Water Supply": (
        "Water Supply Board",
        "water@smartcivic.gov",
        "Er. A. Khan",
    ),
    "Drainage & Sewage": (
        "Sewerage Board",
        "sewerage@smartcivic.gov",
        "Er. P. Nair",
    ),
    "Electricity Supply": (
        "Electricity Department",
        "power@smartcivic.gov",
        "Er. S. Iyer",
    ),
    "Traffic & Signals": (
        "Traffic Police",
        "traffic@smartcivic.gov",
        "Insp. V. Rao",
    ),
    "Public Safety": (
        "Police Department",
        "safety@smartcivic.gov",
        "Insp. K. Verma",
    ),
    "Parks & Trees": (
        "Horticulture Department",
        "parks@smartcivic.gov",
        "Dr. N. Gupta",
    ),
    "Stray Animals": (
        "Municipal Corporation",
        "animals@smartcivic.gov",
        "Mr. J. Das",
    ),
    "Noise Pollution": (
        "Pollution Control Board",
        "noise@smartcivic.gov",
        "Dr. L. Menon",
    ),
    "Air Pollution": (
        "Pollution Control Board",
        "air@smartcivic.gov",
        "Dr. L. Menon",
    ),
    "Encroachment & Construction": (
        "Municipal Corporation",
        "encroachment@smartcivic.gov",
        "Mr. J. Das",
    ),
    "Others": (
        "Municipal Corporation",
        "helpdesk@smartcivic.gov",
        "Ms. R. Singh",
    ),
}

# --------------------------------------------------------------------------- #
# Workflow
# --------------------------------------------------------------------------- #
STATUS_FLOW: tuple[str, ...] = (
    "Submitted",
    "Acknowledged",
    "In Progress",
    "Resolved",
    "Rejected",
    "Closed",
)

OPEN_STATUSES: tuple[str, ...] = ("Submitted", "Acknowledged", "In Progress")
TERMINAL_STATUSES: tuple[str, ...] = ("Resolved", "Rejected", "Closed")

PRIORITIES: tuple[str, ...] = ("Low", "Medium", "High", "Critical")

# Baseline turnaround target (hours) applied per priority.
SLA_HOURS_BY_PRIORITY: dict[str, int] = {
    "Low": 168,      # 7 days
    "Medium": 72,    # 3 days
    "High": 24,      # 1 day
    "Critical": 6,   # 6 hours
}

# Keyword weights used by the rule-based priority engine.
URGENCY_KEYWORDS: dict[str, float] = {
    "urgent": 1.0,
    "immediately": 0.8,
    "emergency": 1.2,
    "danger": 1.4,
    "dangerous": 1.4,
    "hazard": 1.3,
    "accident": 1.5,
    "injury": 1.6,
    "injured": 1.6,
    "death": 2.0,
    "died": 2.0,
    "fire": 1.8,
    "flood": 1.6,
    "flooding": 1.6,
    "collapse": 1.7,
    "collapsed": 1.7,
    "electrocution": 1.9,
    "live wire": 1.8,
    "gas leak": 1.8,
    "open manhole": 1.5,
    "school": 0.7,
    "hospital": 0.9,
    "children": 0.7,
    "hospital": 0.9,
    "night": 0.3,
    "days": 0.3,
    "weeks": 0.5,
    "months": 0.8,
    "overflow": 0.7,
    "spreading": 0.6,
    "disease": 0.9,
    "epidemic": 1.4,
}

# Category-level baseline severity (0 - 1) fed into the priority engine.
CATEGORY_SEVERITY: dict[str, float] = {
    "Public Safety": 0.95,
    "Drainage & Sewage": 0.8,
    "Water Supply": 0.8,
    "Electricity Supply": 0.85,
    "Roads & Potholes": 0.75,
    "Traffic & Signals": 0.8,
    "Garbage & Sanitation": 0.7,
    "Air Pollution": 0.85,
    "Encroachment & Construction": 0.6,
    "Stray Animals": 0.65,
    "Street Lighting": 0.6,
    "Noise Pollution": 0.5,
    "Parks & Trees": 0.5,
    "Others": 0.4,
}
