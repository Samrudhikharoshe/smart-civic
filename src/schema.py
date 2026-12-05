"""Schema definition and reference-data seeding.

The DDL is written in MySQL syntax; :func:`_to_sqlite` rewrites the few
engine-specific fragments so the exact same statements create a SQLite
database.  This keeps the two backends in lock-step.
"""

from __future__ import annotations

import re
from datetime import datetime

from .constants import DEPARTMENTS
from .database import Database

MYSQL_DDL: tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS users (
        user_id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(120) NOT NULL,
        email VARCHAR(160) NOT NULL UNIQUE,
        phone VARCHAR(20),
        password_hash VARCHAR(256) NOT NULL,
        salt VARCHAR(64) NOT NULL,
        role VARCHAR(20) NOT NULL DEFAULT 'citizen',
        created_at DATETIME NOT NULL
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS departments (
        dept_id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(120) NOT NULL UNIQUE,
        email VARCHAR(160),
        head VARCHAR(120),
        category VARCHAR(80) NOT NULL
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS complaints (
        complaint_id INT AUTO_INCREMENT PRIMARY KEY,
        user_id INT,
        title VARCHAR(200) NOT NULL,
        description TEXT NOT NULL,
        category VARCHAR(80) NOT NULL,
        predicted_category VARCHAR(80),
        category_confidence DOUBLE,
        department_id INT,
        priority VARCHAR(20) NOT NULL DEFAULT 'Medium',
        priority_score DOUBLE DEFAULT 0,
        sentiment VARCHAR(20),
        sentiment_score DOUBLE,
        status VARCHAR(30) NOT NULL DEFAULT 'Submitted',
        latitude DOUBLE,
        longitude DOUBLE,
        address VARCHAR(300),
        image_path VARCHAR(300),
        image_quality VARCHAR(200),
        duplicate_of INT,
        upvotes INT NOT NULL DEFAULT 0,
        sla_hours INT NOT NULL DEFAULT 72,
        due_at DATETIME,
        created_at DATETIME NOT NULL,
        updated_at DATETIME NOT NULL,
        resolved_at DATETIME,
        resolution_note TEXT,
        FOREIGN KEY (user_id) REFERENCES users (user_id),
        FOREIGN KEY (department_id) REFERENCES departments (dept_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS complaint_updates (
        update_id INT AUTO_INCREMENT PRIMARY KEY,
        complaint_id INT NOT NULL,
        status VARCHAR(30) NOT NULL,
        note TEXT,
        updated_by INT,
        updated_at DATETIME NOT NULL,
        FOREIGN KEY (complaint_id) REFERENCES complaints (complaint_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS feedback (
        feedback_id INT AUTO_INCREMENT PRIMARY KEY,
        complaint_id INT NOT NULL,
        user_id INT,
        rating INT NOT NULL,
        comment TEXT,
        created_at DATETIME NOT NULL,
        FOREIGN KEY (complaint_id) REFERENCES complaints (complaint_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
)


def _to_sqlite(statement: str) -> str:
    """Translate a MySQL ``CREATE TABLE`` statement to SQLite syntax."""
    sql = statement
    sql = re.sub(
        r"INT\s+AUTO_INCREMENT\s+PRIMARY\s+KEY",
        "INTEGER PRIMARY KEY AUTOINCREMENT",
        sql,
        flags=re.IGNORECASE,
    )
    sql = re.sub(r"\s*ENGINE=\w+\s*(DEFAULT\s+CHARSET=\w+)?", "", sql, flags=re.IGNORECASE)
    return sql.strip()


def create_schema(db: Database) -> None:
    """Create every table required by the application (idempotent)."""
    for statement in MYSQL_DDL:
        ddl = statement.strip() if db.is_mysql else _to_sqlite(statement)
        db.execute(ddl)
    _ensure_indexes(db)


def _ensure_indexes(db: Database) -> None:
    """Create helpful indexes, ignoring engines that do not support them."""
    indexes = (
        ("idx_complaints_status", "complaints", "status"),
        ("idx_complaints_category", "complaints", "category"),
        ("idx_complaints_created", "complaints", "created_at"),
    )
    for name, table, column in indexes:
        try:
            if db.is_mysql:
                db.execute(f"CREATE INDEX {name} ON {table} ({column})")
            else:
                db.execute(
                    f"CREATE INDEX IF NOT EXISTS {name} ON {table} ({column})"
                )
        except Exception:  # noqa: BLE001 - index already exists
            pass


def seed_reference_data(db: Database) -> int:
    """Insert the department catalogue. Returns the number of new rows."""
    created = 0
    for category, (name, email, head) in DEPARTMENTS.items():
        exists = db.query_one("SELECT dept_id FROM departments WHERE name = %s" % db.placeholder, (name,))
        if exists:
            continue
        db.insert(
            "departments",
            {"name": name, "email": email, "head": head, "category": category},
        )
        created += 1
    return created


def department_id_for_category(db: Database, category: str) -> int | None:
    """Resolve the department responsible for a complaint category."""
    dept_name = DEPARTMENTS.get(category, DEPARTMENTS["Others"])[0]
    row = db.query_one(
        f"SELECT dept_id FROM departments WHERE name = {db.placeholder}", (dept_name,)
    )
    return row["dept_id"] if row else None


def now() -> str:
    """Timestamp string accepted by both MySQL DATETIME and SQLite TEXT."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
