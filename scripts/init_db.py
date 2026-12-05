"""Initialise (or reset) the Smart Civic database.

Usage::

    python -m scripts.init_db              # create schema + reference data + demo data
    python -m scripts.init_db --no-demo    # schema + reference data only
    python -m scripts.init_db --reset      # drop all tables first
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import bootstrap, config  # noqa: E402
from src.database import backend_status, get_database  # noqa: E402
from src.schema import create_schema, seed_reference_data  # noqa: E402

TABLES = ("feedback", "complaint_updates", "complaints", "departments", "users")


def drop_tables(db) -> None:
    for table in TABLES:
        try:
            db.execute(f"DROP TABLE IF EXISTS {table}")
        except Exception as exc:  # noqa: BLE001
            print(f"  ! could not drop {table}: {exc}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Initialise the Smart Civic database")
    parser.add_argument("--reset", action="store_true", help="drop existing tables first")
    parser.add_argument("--no-demo", action="store_true", help="skip demo complaints")
    args = parser.parse_args()

    db = get_database()
    print(f"Backend: {db.label}")

    if args.reset:
        print("Dropping existing tables...")
        drop_tables(db)
        db.close()
        from src.database import reset_connection

        reset_connection()
        db = get_database()
        print("Reconnected.")

    create_schema(db)
    print("Schema created.")
    created = seed_reference_data(db)
    print(f"Departments seeded ({created} new).")
    bootstrap.ensure_database(db, seed_demo=not args.no_demo)
    print("Default accounts ensured.")
    if not args.no_demo:
        total = db.scalar("SELECT COUNT(*) FROM complaints")
        print(f"Demo complaints available: {total}")
    print("Status:", backend_status())
    print(f"Configuration file: {config.BASE_DIR / '.env'} (copy .env.example to change settings)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
