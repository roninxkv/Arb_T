import os
import tempfile

os.environ.setdefault("MARKET_DATA_PROVIDER", "mock")
# Tests use a throwaway SQLite file DB instead of Postgres — the ORM models
# only use portable SQLAlchemy types, and this avoids requiring a running
# Postgres just to run the unit/integration suite. Production still targets
# Postgres via DATABASE_URL (see app/config.py).
os.environ.setdefault("DATABASE_URL", f"sqlite:///{tempfile.mkdtemp()}/test.db")

import pytest
from fastapi.testclient import TestClient

from app import models  # noqa: F401  (registers all tables on Base.metadata)
from app.db import Base, engine
from app.main import create_app


@pytest.fixture
def client() -> TestClient:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    return TestClient(create_app())
