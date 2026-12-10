import os
from uuid import uuid4

import pymupdf
import pytest
from app.core import config
from app.database.store import Store
from app.main import create_app
from fastapi.testclient import TestClient


@pytest.fixture(autouse=True)
def isolated_providers(monkeypatch):
    monkeypatch.setattr(config, "ADZUNA_APP_KEY", "")
    monkeypatch.setattr(config, "ADZUNA_APP_ID", "")
    monkeypatch.setattr(config, "LLM_API_KEY", "")
    monkeypatch.setattr(config, "DEMO_ENABLED", True)


@pytest.fixture
def store(tmp_path):
    mongo_url = os.getenv("CAREERPILOT_TEST_MONGO_URL", "")
    name = "careerpilot_test_" + uuid4().hex
    database = Store(str(tmp_path / "test.db"), mongo_url, name)
    yield database
    if database.client is not None:
        database.client.drop_database(name)
        database.client.close()


@pytest.fixture
def app(store):
    return create_app(store, secret="careerpilot-fixtures-only-secret-key-32+")


@pytest.fixture
def client(app):
    with TestClient(app) as client:
        yield client


@pytest.fixture
def pdf():
    with pymupdf.open() as doc:
        page = doc.new_page()
        page.insert_text(
            (72, 72),
            "Education\nB.Tech ECE\n\nSkills\nPython, React, MongoDB\n\nProjects\nInventory management using MongoDB",
        )
        return doc.tobytes()


def signup(client, email="student@example.test"):
    return client.post(
        "/api/auth/register",
        json={"name": "Test Student", "email": email, "password": "career/testing-123"},
    )
