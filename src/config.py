"""Central configuration for the Smart Civic application.

Values are read from environment variables, optionally supplied through a
``.env`` file located in the project root.  No third-party dependency is
required to load the file (a tiny parser is implemented below) so the module
can be imported by scripts before ``pip install`` has fully completed.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

# --------------------------------------------------------------------------- #
# Paths
# --------------------------------------------------------------------------- #
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
MODELS_DIR = DATA_DIR / "models"
UPLOADS_DIR = DATA_DIR / "uploads"
DATASET_PATH = DATA_DIR / "complaints_dataset.csv"
MODEL_PATH = MODELS_DIR / "category_classifier.joblib"
DEEP_MODEL_PATH = MODELS_DIR / "category_lstm.pt"
VOCAB_PATH = MODELS_DIR / "vocab.json"

for _directory in (DATA_DIR, MODELS_DIR, UPLOADS_DIR):
    _directory.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------------------------------- #
# Minimal .env loader
# --------------------------------------------------------------------------- #
def load_dotenv(path: Path | None = None) -> None:
    """Populate ``os.environ`` from a ``.env`` file (existing vars win)."""
    env_path = path or (BASE_DIR / ".env")
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, value)


load_dotenv()


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _get(name: str, default: str) -> str:
    return os.environ.get(name, default)


def _get_bool(name: str, default: bool) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def _get_int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, str(default)))
    except (TypeError, ValueError):
        return default


def _get_float(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, str(default)))
    except (TypeError, ValueError):
        return default


def _resolve_path(value: str, default: Path) -> Path:
    path = Path(value) if value else default
    if not path.is_absolute():
        path = BASE_DIR / path
    return path


# --------------------------------------------------------------------------- #
# Settings
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class Settings:
    app_name: str = "Smart Civic"
    app_tagline: str = "AI-powered Smart Complaint & Civic Issue Management"

    # database
    db_backend: str = _get("DB_BACKEND", "auto").lower()
    mysql_host: str = _get("MYSQL_HOST", "localhost")
    mysql_port: int = _get_int("MYSQL_PORT", 3306)
    mysql_user: str = _get("MYSQL_USER", "root")
    mysql_password: str = _get("MYSQL_PASSWORD", "")
    mysql_database: str = _get("MYSQL_DATABASE", "smart_civic")
    sqlite_path: Path = field(
        default_factory=lambda: _resolve_path(_get("SQLITE_PATH", ""), DATA_DIR / "civic.db")
    )
    allow_db_fallback: bool = _get_bool("ALLOW_DB_FALLBACK", True)
    seed_on_start: bool = _get_bool("SEED_ON_START", True)

    # geolocation
    default_city: str = _get("DEFAULT_CITY", "New Delhi")
    default_lat: float = _get_float("DEFAULT_LAT", 28.6139)
    default_lon: float = _get_float("DEFAULT_LON", 77.2090)
    geocoder: str = _get("GEOCODER", "offline").lower()

    @property
    def mysql_dsn(self) -> str:
        return f"mysql://{self.mysql_user}@{self.mysql_host}:{self.mysql_port}/{self.mysql_database}"


SETTINGS = Settings()
