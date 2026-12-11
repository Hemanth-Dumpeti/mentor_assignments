"""Tests run against an in-memory SQLite database, so no MySQL server is needed.
These environment variables must be set BEFORE the app is imported."""
import os

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["LOG_TO_FILE"] = "false"
os.environ["API_KEY"] = ""

import pytest  # noqa: E402

from app.db import SessionLocal, reset_database  # noqa: E402
from app.seed import seed_sample_data  # noqa: E402


@pytest.fixture(autouse=True)
def fresh_data():
    reset_database()
    with SessionLocal() as db:
        seed_sample_data(db)
    yield
