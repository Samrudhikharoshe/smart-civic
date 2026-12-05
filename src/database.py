"""Database access layer.

A single :class:`Database` object wraps either a MySQL connection (through
PyMySQL) or a local SQLite file so that the rest of the application can run
the same SQL against both engines.  The only differences are the parameter
placeholder style and the auto-increment syntax, both handled here and in
:mod:`src.schema`.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from typing import Any, Iterator, Sequence

from . import config

try:  # pragma: no cover - import guard
    import pymysql
    from pymysql.cursors import DictCursor
except Exception:  # pragma: no cover
    pymysql = None
    DictCursor = None


class DatabaseError(RuntimeError):
    """Raised when no database backend can be reached."""


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _quote_ident(name: str) -> str:
    safe = name.strip().replace("`", "")
    return f"`{safe}`"


class Database:
    """Thin, backend-agnostic SQL wrapper."""

    def __init__(
        self,
        kind: str,
        *,
        host: str = "localhost",
        port: int = 3306,
        user: str = "root",
        password: str = "",
        database: str = "smart_civic",
        path: str | None = None,
    ) -> None:
        if kind not in {"mysql", "sqlite"}:
            raise ValueError(f"Unsupported backend: {kind}")
        self.kind = kind
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.database = database
        self.path = path
        self._conn = None  # kept only for MySQL

    # ------------------------------------------------------------------ #
    # Properties
    # ------------------------------------------------------------------ #
    @property
    def placeholder(self) -> str:
        return "%s" if self.kind == "mysql" else "?"

    @property
    def is_mysql(self) -> bool:
        return self.kind == "mysql"

    @property
    def label(self) -> str:
        if self.kind == "mysql":
            return f"MySQL {self.user}@{self.host}:{self.port}/{self.database}"
        return f"SQLite ({self.path})"

    # ------------------------------------------------------------------ #
    # Connection handling
    # ------------------------------------------------------------------ #
    def _connect_mysql(self):
        if pymysql is None:  # pragma: no cover
            raise DatabaseError("PyMySQL is not installed. Run: pip install PyMySQL")
        server = pymysql.connect(
            host=self.host,
            port=self.port,
            user=self.user,
            password=self.password,
            connect_timeout=5,
            charset="utf8mb4",
        )
        try:
            with server.cursor() as cur:
                cur.execute(
                    f"CREATE DATABASE IF NOT EXISTS {_quote_ident(self.database)} "
                    "DEFAULT CHARACTER SET utf8mb4"
                )
        finally:
            server.close()
        return pymysql.connect(
            host=self.host,
            port=self.port,
            user=self.user,
            password=self.password,
            database=self.database,
            charset="utf8mb4",
            cursorclass=DictCursor,
            autocommit=True,
            connect_timeout=5,
        )

    @contextmanager
    def cursor(self) -> Iterator[Any]:
        """Yield a cursor and commit / clean up automatically."""
        if self.kind == "mysql":
            if self._conn is None:
                self._conn = self._connect_mysql()
            else:
                self._conn.ping(reconnect=True)
            cur = self._conn.cursor()
            try:
                yield cur
            finally:
                cur.close()
        else:
            conn = sqlite3.connect(self.path or ":memory:", check_same_thread=False)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON")
            cur = conn.cursor()
            try:
                yield cur
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                cur.close()
                conn.close()

    def close(self) -> None:
        if self._conn is not None:
            try:
                self._conn.close()
            finally:
                self._conn = None

    # ------------------------------------------------------------------ #
    # Query helpers
    # ------------------------------------------------------------------ #
    def query(self, sql: str, params: Sequence[Any] = ()) -> list[dict[str, Any]]:
        with self.cursor() as cur:
            cur.execute(sql, tuple(params))
            rows = cur.fetchall()
        return [dict(row) for row in rows]

    def query_one(self, sql: str, params: Sequence[Any] = ()) -> dict[str, Any] | None:
        rows = self.query(sql, params)
        return rows[0] if rows else None

    def scalar(self, sql: str, params: Sequence[Any] = (), default: Any = None) -> Any:
        row = self.query_one(sql, params)
        if not row:
            return default
        return next(iter(row.values()), default)

    def execute(self, sql: str, params: Sequence[Any] = ()) -> int:
        """Run a statement, returning the last inserted row id (if any)."""
        with self.cursor() as cur:
            cur.execute(sql, tuple(params))
            return cur.lastrowid or 0

    def execute_many(self, sql: str, seq_params: Sequence[Sequence[Any]]) -> None:
        with self.cursor() as cur:
            cur.executemany(sql, [tuple(p) for p in seq_params])

    def insert(self, table: str, data: dict[str, Any]) -> int:
        columns = list(data.keys())
        col_sql = ", ".join(_quote_ident(c) for c in columns)
        placeholders = ", ".join([self.placeholder] * len(columns))
        sql = (
            f"INSERT INTO {_quote_ident(table)} ({col_sql}) VALUES ({placeholders})"
        )
        return self.execute(sql, [data[c] for c in columns])

    def update(
        self,
        table: str,
        data: dict[str, Any],
        where: str,
        where_params: Sequence[Any] = (),
    ) -> int:
        assignments = ", ".join(
            f"{_quote_ident(col)} = {self.placeholder}" for col in data
        )
        sql = f"UPDATE {_quote_ident(table)} SET {assignments} WHERE {where}"
        with self.cursor() as cur:
            cur.execute(sql, tuple(list(data.values()) + list(where_params)))
            return cur.rowcount

    def table_names(self) -> list[str]:
        if self.kind == "mysql":
            rows = self.query("SHOW TABLES")
            return [next(iter(r.values())) for r in rows]
        rows = self.query("SELECT name FROM sqlite_master WHERE type='table'")
        return [r["name"] for r in rows]


# --------------------------------------------------------------------------- #
# Backend resolution (MySQL first, optional SQLite fallback)
# --------------------------------------------------------------------------- #
_db: Database | None = None
_db_status: str = ""


def _mysql_database() -> Database:
    return Database(
        "mysql",
        host=config.SETTINGS.mysql_host,
        port=config.SETTINGS.mysql_port,
        user=config.SETTINGS.mysql_user,
        password=config.SETTINGS.mysql_password,
        database=config.SETTINGS.mysql_database,
    )


def _sqlite_database() -> Database:
    path = config.SETTINGS.sqlite_path
    path.parent.mkdir(parents=True, exist_ok=True)
    return Database("sqlite", path=str(path), database=path.stem)


def get_database(force_reload: bool = False) -> Database:
    """Return the active database, honouring ``DB_BACKEND`` and fallback."""
    global _db, _db_status
    if _db is not None and not force_reload:
        return _db

    backend = config.SETTINGS.db_backend

    if backend == "sqlite":
        _db = _sqlite_database()
        _db_status = f"SQLite backend forced by configuration ({_db.path})."
        return _db

    try:
        _db = _mysql_database()
        _db.query("SELECT 1")  # quick connectivity probe
        _db_status = f"Connected to {_db.label}."
        return _db
    except Exception as exc:  # noqa: BLE001 - surface any driver/network error
        if backend == "mysql" or not config.SETTINGS.allow_db_fallback:
            raise DatabaseError(
                f"Unable to connect to MySQL ({config.SETTINGS.mysql_dsn}): {exc}"
            ) from exc
        _db = _sqlite_database()
        _db_status = (
            f"MySQL unavailable ({exc}); using SQLite fallback at {_db.path}."
        )
        return _db


def backend_status() -> str:
    """Human-readable description of the currently active backend."""
    get_database()
    return _db_status


def reset_connection() -> None:
    global _db
    if _db is not None:
        _db.close()
    _db = None
