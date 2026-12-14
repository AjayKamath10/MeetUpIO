import asyncio
import os
import sys

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool
from sqlmodel import SQLModel

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app.core.db import get_session  # noqa: E402
from app.core.config import settings  # noqa: E402
import app.models.event, app.models.participant, app.models.availability  # noqa: E402,F401
import app.models.location, app.models.venue  # noqa: E402,F401
from main import app  # noqa: E402


@pytest.fixture
def client(tmp_path):
    """TestClient on a throwaway sqlite file. Lifespan is NOT run (no Postgres, no seeding)."""
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'test.db'}", poolclass=NullPool)

    async def create_tables():
        async with engine.begin() as conn:
            await conn.run_sync(SQLModel.metadata.create_all)

    asyncio.run(create_tables())
    maker = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async def override_session():
        async with maker() as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    # No real Places calls from tests.
    original_key = settings.GOOGLE_PLACES_API_KEY
    settings.GOOGLE_PLACES_API_KEY = ""
    try:
        yield TestClient(app)
    finally:
        settings.GOOGLE_PLACES_API_KEY = original_key
        app.dependency_overrides.clear()
        asyncio.run(engine.dispose())


def make_event(client, **overrides):
    body = {
        "title": "Dinner",
        "window_start": "2026-12-06T00:00:00",
        "window_end": "2026-12-08T00:00:00",
        "event_type": "food",
    }
    body.update(overrides)
    r = client.post("/api/events/", json=body)
    assert r.status_code == 201, r.text
    return r.json()


def join_payload(name="Asha", hour_start=10, hour_end=12, **overrides):
    body = {
        "name": name,
        "location_name": "Indiranagar, Bengaluru",
        "availabilities": [
            {
                "start_time": f"2026-12-06T{hour_start:02d}:00:00",
                "end_time": f"2026-12-06T{hour_end:02d}:00:00",
            }
        ],
    }
    body.update(overrides)
    return body
