"""Authentication and user management (password hashing with PBKDF2)."""

from __future__ import annotations

import hashlib
import hmac
import os
from typing import Any

from .constants import APP_ROLES
from .database import Database
from .schema import now

_ITERATIONS = 120_000
_SALT_BYTES = 16


def hash_password(password: str, salt: str | None = None) -> tuple[str, str]:
    """Return ``(hash_hex, salt_hex)``."""
    salt = salt or os.urandom(_SALT_BYTES).hex()
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), _ITERATIONS
    )
    return digest.hex(), salt


def verify_password(password: str, password_hash: str, salt: str) -> bool:
    digest, _ = hash_password(password, salt)
    return hmac.compare_digest(digest, password_hash)


def register(
    db: Database,
    name: str,
    email: str,
    password: str,
    phone: str | None = None,
    role: str = "citizen",
) -> int:
    """Create a user. Raises ``ValueError`` on validation problems."""
    name = (name or "").strip()
    email = (email or "").strip().lower()
    if not name or not email or not password:
        raise ValueError("Name, e-mail and password are required.")
    if "@" not in email:
        raise ValueError("Please enter a valid e-mail address.")
    if len(password) < 6:
        raise ValueError("Password must be at least 6 characters long.")
    if role not in APP_ROLES:
        raise ValueError(f"Unknown role: {role}")

    existing = db.query_one(
        f"SELECT user_id FROM users WHERE email = {db.placeholder}", (email,)
    )
    if existing:
        raise ValueError("An account with this e-mail already exists.")

    password_hash, salt = hash_password(password)
    return db.insert(
        "users",
        {
            "name": name,
            "email": email,
            "phone": (phone or "").strip() or None,
            "password_hash": password_hash,
            "salt": salt,
            "role": role,
            "created_at": now(),
        },
    )


def authenticate(db: Database, email: str, password: str) -> dict[str, Any] | None:
    """Return the user row when credentials are valid, else ``None``."""
    row = db.query_one(
        f"SELECT * FROM users WHERE email = {db.placeholder}", ((email or "").strip().lower(),)
    )
    if not row:
        return None
    if verify_password(password, row["password_hash"], row["salt"]):
        return row
    return None


def get_user(db: Database, user_id: int) -> dict[str, Any] | None:
    return db.query_one(
        f"SELECT * FROM users WHERE user_id = {db.placeholder}", (user_id,)
    )


def list_users(db: Database, role: str | None = None) -> list[dict[str, Any]]:
    if role:
        return db.query(
            f"SELECT * FROM users WHERE role = {db.placeholder} ORDER BY created_at DESC",
            (role,),
        )
    return db.query("SELECT * FROM users ORDER BY created_at DESC")
