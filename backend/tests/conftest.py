from pathlib import Path
from secrets import token_urlsafe

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from hub.auth import password_hash
from hub.db import get_db, make_engine
from hub.main import app
from hub.models import EventEdition, Staff

USER = "reviewer@test.example"
PASSWORD = token_urlsafe(18)
HEADERS = {"X-Hub-Request": "1"}


@pytest.fixture
def system(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'integration.db'}"
    engine = make_engine(url)
    from hub import db
    monkeypatch.setattr(db, "engine", engine)
    monkeypatch.setattr(db, "database_url", url)
    monkeypatch.delenv("HUB_RECAP_PROVIDER", raising=False)
    root = Path(__file__).resolve().parents[1]
    command.upgrade(Config(str(root / "alembic.ini")), "head")
    sessions = sessionmaker(engine, expire_on_commit=False)
    with sessions.begin() as session:
        session.add_all([
            EventEdition(name="Demo", timezone="America/Los_Angeles"),
            EventEdition(name="Closed edition", timezone="America/New_York", accepts_inquiries=False),
            Staff(name="Test Reviewer", email=USER, password_hash=password_hash(PASSWORD)),
            Staff(name="Former Staff", email="former@test.example", active=False, password_hash=password_hash(PASSWORD)),
        ])

    def database():
        with sessions() as session:
            yield session

    app.dependency_overrides[get_db] = database
    with TestClient(app) as client:
        yield client, sessions
    app.dependency_overrides.clear()
    engine.dispose()


@pytest.fixture
def staff_client(system):
    client, _ = system
    response = client.post("/api/auth/login", headers=HEADERS, json={"email": USER, "password": PASSWORD})
    assert response.status_code == 200
    client.headers.update(HEADERS)
    return client
