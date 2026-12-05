"""Business logic for complaints, updates, feedback and analytics."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from .ai_engine import Analysis
from .constants import (
    CATEGORIES,
    OPEN_STATUSES,
    PRIORITIES,
    STATUS_FLOW,
)
from .database import Database
from .priority import priority_rank
from .schema import department_id_for_category, now

_PRIORITY_ORDER_SQL = (
    "CASE c.priority "
    "WHEN 'Critical' THEN 0 WHEN 'High' THEN 1 "
    "WHEN 'Medium' THEN 2 ELSE 3 END"
)


# --------------------------------------------------------------------------- #
# Complaints
# --------------------------------------------------------------------------- #
def create_complaint(
    db: Database,
    *,
    user_id: int | None,
    title: str,
    description: str,
    category: str,
    analysis: Analysis,
    latitude: float | None = None,
    longitude: float | None = None,
    address: str | None = None,
    status: str = "Submitted",
) -> int:
    """Insert a complaint together with its AI analysis."""
    timestamp = now()
    due = datetime.now() + timedelta(hours=_sla(analysis.priority))
    duplicate_of = analysis.duplicates[0]["complaint_id"] if analysis.duplicates else None

    payload: dict[str, Any] = {
        "user_id": user_id,
        "title": title.strip(),
        "description": description.strip(),
        "category": category,
        "predicted_category": analysis.predicted_category,
        "category_confidence": analysis.category_confidence,
        "department_id": analysis.department_id
        or department_id_for_category(db, category),
        "priority": analysis.priority,
        "priority_score": analysis.priority_score,
        "sentiment": analysis.sentiment,
        "sentiment_score": analysis.sentiment_score,
        "status": status,
        "latitude": latitude,
        "longitude": longitude,
        "address": address,
        "image_path": analysis.image_path,
        "image_quality": analysis.image_summary,
        "duplicate_of": duplicate_of,
        "upvotes": 0,
        "sla_hours": _sla(analysis.priority),
        "due_at": due.strftime("%Y-%m-%d %H:%M:%S"),
        "created_at": timestamp,
        "updated_at": timestamp,
        "resolved_at": None,
        "resolution_note": None,
    }
    complaint_id = db.insert("complaints", payload)
    add_update(
        db,
        complaint_id,
        status,
        note="Complaint registered and automatically analysed.",
        updated_by=user_id,
    )
    return complaint_id


def _sla(priority: str) -> int:
    from .priority import sla_hours_for

    return sla_hours_for(priority)


def get_complaint(db: Database, complaint_id: int) -> dict[str, Any] | None:
    return db.query_one(
        "SELECT c.*, d.name AS department, d.email AS department_email, u.name AS citizen, "
        "u.email AS citizen_email "
        "FROM complaints c "
        "LEFT JOIN departments d ON c.department_id = d.dept_id "
        "LEFT JOIN users u ON c.user_id = u.user_id "
        f"WHERE c.complaint_id = {db.placeholder}",
        (complaint_id,),
    )


def list_complaints(
    db: Database,
    *,
    user_id: int | None = None,
    status: str | None = None,
    category: str | None = None,
    priority: str | None = None,
    department_id: int | None = None,
    search: str | None = None,
    only_open: bool = False,
    order_by: str = "priority",
    limit: int | None = None,
) -> list[dict[str, Any]]:
    """Query complaints with optional filters."""
    where: list[str] = []
    params: list[Any] = []

    if user_id is not None:
        where.append(f"c.user_id = {db.placeholder}")
        params.append(user_id)
    if status:
        where.append(f"c.status = {db.placeholder}")
        params.append(status)
    if category:
        where.append(f"c.category = {db.placeholder}")
        params.append(category)
    if priority:
        where.append(f"c.priority = {db.placeholder}")
        params.append(priority)
    if department_id is not None:
        where.append(f"c.department_id = {db.placeholder}")
        params.append(department_id)
    if search:
        where.append(
            f"(c.title LIKE {db.placeholder} OR c.description LIKE {db.placeholder} "
            f"OR c.address LIKE {db.placeholder})"
        )
        params.extend([f"%{search}%"] * 3)
    if only_open:
        placeholders = ", ".join([db.placeholder] * len(OPEN_STATUSES))
        where.append(f"c.status IN ({placeholders})")
        params.extend(OPEN_STATUSES)

    clause = ("WHERE " + " AND ".join(where)) if where else ""
    order = {
        "priority": f"{_PRIORITY_ORDER_SQL}, c.created_at DESC",
        "newest": "c.created_at DESC",
        "oldest": "c.created_at ASC",
        "upvotes": "c.upvotes DESC, c.created_at DESC",
    }.get(order_by, "c.created_at DESC")

    sql = (
        "SELECT c.*, d.name AS department, u.name AS citizen "
        "FROM complaints c "
        "LEFT JOIN departments d ON c.department_id = d.dept_id "
        "LEFT JOIN users u ON c.user_id = u.user_id "
        f"{clause} ORDER BY {order}"
    )
    if limit:
        sql += f" LIMIT {int(limit)}"
    return db.query(sql, params)


def update_status(
    db: Database,
    complaint_id: int,
    status: str,
    *,
    note: str | None = None,
    updated_by: int | None = None,
    resolution_note: str | None = None,
) -> None:
    if status not in STATUS_FLOW:
        raise ValueError(f"Unknown status: {status}")
    timestamp = now()
    payload: dict[str, Any] = {"status": status, "updated_at": timestamp}
    if status == "Resolved":
        payload["resolved_at"] = timestamp
        if resolution_note:
            payload["resolution_note"] = resolution_note
    db.update("complaints", payload, f"complaint_id = {db.placeholder}", (complaint_id,))
    add_update(
        db,
        complaint_id,
        status,
        note=note or f"Status changed to {status}.",
        updated_by=updated_by,
    )


def upvote(db: Database, complaint_id: int) -> None:
    db.execute(
        f"UPDATE complaints SET upvotes = upvotes + 1, "
        f"updated_at = {db.placeholder} WHERE complaint_id = {db.placeholder}",
        (now(), complaint_id),
    )


# --------------------------------------------------------------------------- #
# Updates timeline
# --------------------------------------------------------------------------- #
def add_update(
    db: Database,
    complaint_id: int,
    status: str,
    note: str | None = None,
    updated_by: int | None = None,
) -> int:
    return db.insert(
        "complaint_updates",
        {
            "complaint_id": complaint_id,
            "status": status,
            "note": note,
            "updated_by": updated_by,
            "updated_at": now(),
        },
    )


def get_updates(db: Database, complaint_id: int) -> list[dict[str, Any]]:
    return db.query(
        "SELECT cu.*, u.name AS author, u.role AS author_role "
        "FROM complaint_updates cu "
        "LEFT JOIN users u ON cu.updated_by = u.user_id "
        f"WHERE cu.complaint_id = {db.placeholder} ORDER BY cu.updated_at ASC, cu.update_id ASC",
        (complaint_id,),
    )


# --------------------------------------------------------------------------- #
# Feedback
# --------------------------------------------------------------------------- #
def add_feedback(
    db: Database,
    complaint_id: int,
    *,
    user_id: int | None,
    rating: int,
    comment: str | None = None,
) -> int:
    rating = max(1, min(5, int(rating)))
    return db.insert(
        "feedback",
        {
            "complaint_id": complaint_id,
            "user_id": user_id,
            "rating": rating,
            "comment": comment,
            "created_at": now(),
        },
    )


def get_feedback(db: Database, complaint_id: int) -> list[dict[str, Any]]:
    return db.query(
        "SELECT f.*, u.name AS author FROM feedback f "
        "LEFT JOIN users u ON f.user_id = u.user_id "
        f"WHERE f.complaint_id = {db.placeholder} ORDER BY f.created_at DESC",
        (complaint_id,),
    )


# --------------------------------------------------------------------------- #
# Analytics
# --------------------------------------------------------------------------- #
def _group_counts(db: Database, column: str) -> dict[str, int]:
    rows = db.query(f"SELECT {column} AS k, COUNT(*) AS n FROM complaints GROUP BY {column}")
    return {(row["k"] or "Unknown"): int(row["n"]) for row in rows}


def dashboard_stats(db: Database) -> dict[str, Any]:
    """Aggregate statistics used by the dashboard and reports."""
    total = int(db.scalar("SELECT COUNT(*) FROM complaints", default=0) or 0)
    by_status = _group_counts(db, "status")
    by_category = _group_counts(db, "category")
    by_priority = _group_counts(db, "priority")

    open_count = sum(by_status.get(status, 0) for status in OPEN_STATUSES)
    resolved_count = by_status.get("Resolved", 0)

    # trend over the last 14 days (portable via substring on the timestamp)
    trend_rows = db.query(
        "SELECT substr(created_at, 1, 10) AS day, COUNT(*) AS n "
        "FROM complaints GROUP BY substr(created_at, 1, 10) ORDER BY day ASC"
    )
    trend = {row["day"]: int(row["n"]) for row in trend_rows if row["day"]}

    resolved_rows = db.query(
        "SELECT created_at, resolved_at FROM complaints "
        "WHERE resolved_at IS NOT NULL AND resolved_at <> ''"
    )
    durations: list[float] = []
    for row in resolved_rows:
        try:
            start = _parse(row["created_at"])
            end = _parse(row["resolved_at"])
            durations.append((end - start).total_seconds() / 3600.0)
        except Exception:  # noqa: BLE001
            continue
    avg_resolution = round(sum(durations) / len(durations), 2) if durations else None

    timestamp = now()
    breaches = db.query(
        "SELECT COUNT(*) AS n FROM complaints "
        f"WHERE due_at IS NOT NULL AND due_at < {db.placeholder} "
        f"AND status NOT IN ({', '.join([db.placeholder] * len(('Resolved', 'Rejected', 'Closed')))})",
        (timestamp, "Resolved", "Rejected", "Closed"),
    )
    sla_breaches = int(breaches[0]["n"]) if breaches else 0

    users_count = int(db.scalar("SELECT COUNT(*) FROM users", default=0) or 0)
    avg_rating = db.scalar("SELECT AVG(rating) FROM feedback", default=None)

    return {
        "total": total,
        "open": open_count,
        "resolved": resolved_count,
        "sla_breaches": sla_breaches,
        "users": users_count,
        "avg_resolution_hours": avg_resolution,
        "avg_rating": round(float(avg_rating), 2) if avg_rating is not None else None,
        "by_status": by_status,
        "by_category": by_category,
        "by_priority": by_priority,
        "trend": trend,
        "categories": list(CATEGORIES),
        "priorities": list(PRIORITIES),
    }


def _parse(value: Any) -> datetime:
    if isinstance(value, datetime):
        return value
    text = str(value).replace("T", " ").strip()
    for fmt in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    return datetime.strptime(text[:19], "%Y-%m-%d %H:%M:%S")


def overdue_complaints(db: Database, limit: int = 50) -> list[dict[str, Any]]:
    placeholders = ", ".join([db.placeholder] * len(OPEN_STATUSES))
    return db.query(
        "SELECT c.*, d.name AS department FROM complaints c "
        "LEFT JOIN departments d ON c.department_id = d.dept_id "
        f"WHERE c.due_at IS NOT NULL AND c.due_at < {db.placeholder} "
        f"AND c.status IN ({placeholders}) ORDER BY c.due_at ASC LIMIT {int(limit)}",
        (now(), *OPEN_STATUSES),
    )
