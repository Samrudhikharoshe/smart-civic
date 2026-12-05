"""Shared pytest fixtures."""

import pytest

from src.database import Database
from src.schema import create_schema, seed_reference_data


@pytest.fixture()
def db(tmp_path):
    """A fresh SQLite database with schema and reference data."""
    database = Database("sqlite", path=str(tmp_path / "test.db"), database="test")
    create_schema(database)
    seed_reference_data(database)
    yield database
    database.close()
