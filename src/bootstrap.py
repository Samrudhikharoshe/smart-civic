"""First-run initialisation: schema, reference data and demo content."""

from __future__ import annotations

import random
from datetime import datetime, timedelta
from typing import Any

from . import auth, config
from .ai_engine import analyse_complaint
from .constants import CATEGORIES, PRIORITIES
from .database import Database, get_database
from .schema import create_schema, now, seed_reference_data
from . import services

ADMIN_EMAIL = "admin@smartcivic.gov"
ADMIN_PASSWORD = "Admin@123"
OFFICIAL_EMAIL = "official@smartcivic.gov"
OFFICIAL_PASSWORD = "Official@123"
CITIZEN_EMAIL = "citizen@smartcivic.gov"
CITIZEN_PASSWORD = "Citizen@123"


def ensure_database(db: Database | None = None, seed_demo: bool | None = None) -> Database:
    """Create the schema, reference data and default accounts if needed."""
    db = db or get_database()
    create_schema(db)
    seed_reference_data(db)
    _ensure_default_users(db)
    if seed_demo is None:
        seed_demo = config.SETTINGS.seed_on_start
    if seed_demo:
        _ensure_demo_complaints(db)
    return db


def _ensure_default_users(db: Database) -> None:
    defaults = (
        ("City Administrator", ADMIN_EMAIL, ADMIN_PASSWORD, "admin", "1800-000-001"),
        ("Field Officer", OFFICIAL_EMAIL, OFFICIAL_PASSWORD, "official", "1800-000-002"),
        ("Demo Citizen", CITIZEN_EMAIL, CITIZEN_PASSWORD, "citizen", "1800-000-003"),
    )
    for name, email, password, role, phone in defaults:
        existing = db.query_one(
            f"SELECT user_id FROM users WHERE email = {db.placeholder}", (email,)
        )
        if not existing:
            auth.register(db, name, email, password, phone=phone, role=role)


def _ensure_demo_complaints(db: Database, count: int = 36) -> None:
    existing = int(db.scalar("SELECT COUNT(*) FROM complaints", default=0) or 0)
    if existing > 0:
        return

    dataset = _load_dataset_rows(count)
    citizen = db.query_one(
        f"SELECT user_id FROM users WHERE email = {db.placeholder}", (CITIZEN_EMAIL,)
    )
    citizen_id = citizen["user_id"] if citizen else None

    rng = random.Random(2024)
    center_lat, center_lon = config.SETTINGS.default_lat, config.SETTINGS.default_lon
    statuses = ["Submitted", "Acknowledged", "In Progress", "Resolved", "Resolved", "Rejected"]

    for index, row in enumerate(dataset):
        latitude = center_lat + rng.uniform(-0.05, 0.05)
        longitude = center_lon + rng.uniform(-0.05, 0.05)
        analysis = analyse_complaint(
            db,
            title=row["title"],
            description=row["description"],
            selected_category=row.get("category", "Others"),
            latitude=latitude,
            longitude=longitude,
            check_duplicates=False,
        )
        status = statuses[index % len(statuses)]
        complaint_id = services.create_complaint(
            db,
            user_id=citizen_id,
            title=row["title"],
            description=row["description"],
            category=analysis.effective_category,
            analysis=analysis,
            latitude=latitude,
            longitude=longitude,
            address=row.get("address") or f"Near {config.SETTINGS.default_city}",
            status=status,
        )
        _age_complaint(db, complaint_id, rng, status)
        db.update(
            "complaints",
            {"upvotes": rng.randint(0, 12)},
            f"complaint_id = {db.placeholder}",
            (complaint_id,),
        )


def _age_complaint(db: Database, complaint_id: int, rng: random.Random, status: str) -> None:
    """Backdate a seeded complaint so the dashboard shows a realistic trend."""
    created = datetime.now() - timedelta(days=rng.randint(0, 20), hours=rng.randint(0, 23))
    payload: dict[str, Any] = {
        "created_at": created.strftime("%Y-%m-%d %H:%M:%S"),
        "updated_at": created.strftime("%Y-%m-%d %H:%M:%S"),
    }
    if status == "Resolved":
        resolved = created + timedelta(hours=rng.randint(4, 120))
        payload["resolved_at"] = resolved.strftime("%Y-%m-%d %H:%M:%S")
        payload["resolution_note"] = "Issue inspected on site and rectified by the field team."
    db.update("complaints", payload, f"complaint_id = {db.placeholder}", (complaint_id,))
    db.update(
        "complaint_updates",
        {"updated_at": created.strftime("%Y-%m-%d %H:%M:%S")},
        f"complaint_id = {db.placeholder}",
        (complaint_id,),
    )


def _load_dataset_rows(count: int) -> list[dict[str, str]]:
    import csv

    path = config.DATASET_PATH
    if path.exists():
        with path.open("r", encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        return rows[:count]

    # fall back to simple generated rows if the dataset has not been built yet
    from scripts.generate_dataset import build_rows  # type: ignore

    return build_rows(count)  # pragma: no cover
