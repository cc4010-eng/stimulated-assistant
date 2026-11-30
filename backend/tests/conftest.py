from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.clock import get_clock
from app.db import Base, get_db
from app.main import app
from app.storage import LocalStorage, get_storage
from tests.helpers import FakeClock


@pytest.fixture
def client() -> Iterator[TestClient]:
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    TestSession = sessionmaker(bind=engine, expire_on_commit=False)

    def override_get_db():
        with TestSession() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def clock():
    fake = FakeClock()
    app.dependency_overrides[get_clock] = lambda: fake
    return fake


@pytest.fixture
def material_id(client, tmp_path):
    """A transcribed recording with three confirmed moments."""
    app.dependency_overrides[get_storage] = lambda: LocalStorage(str(tmp_path))
    study_id = client.post("/studies", json={"title": "Pilot"}).json()["id"]
    material = client.post(
        f"/studies/{study_id}/materials", files={"file": ("lesson.m4a", b"audio", "audio/mp4")}
    ).json()
    for timestamp_ms, question in [
        (2000, "Why did you open with this comparison?"),
        (9100, "You paused here. What did you notice?"),
        (14000, "What made you call on Lin?"),
    ]:
        client.post(
            f"/materials/{material['id']}/moments",
            json={"timestamp_ms": timestamp_ms, "question": question},
        )
    return material["id"]
