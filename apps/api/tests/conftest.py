from collections.abc import Callable, Iterator
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, create_engine

from app.clock import utc_now
from app.config import Settings, get_settings
from app.db import get_session
from app.main import create_app
from app.seed import seed

# The API's "now" in every test: a Wednesday in July, so the 4-week demand window has no DST change in it.
NOW = datetime(2026, 7, 8, 12, 0, tzinfo=UTC)


@pytest.fixture
def now() -> datetime:
    return NOW


@pytest.fixture
def engine() -> Iterator[Engine]:
    """A fresh in-memory SQLite database per test [X-TST-03], seeded as of `NOW`."""
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    seed(engine, NOW)
    yield engine
    engine.dispose()


@pytest.fixture
def make_client(engine: Engine) -> Callable[..., TestClient]:
    """A client on the per-test database. Not entered as a context manager, so the startup seed never runs."""

    def make(*, is_demo_mode: bool = True) -> TestClient:
        app = create_app()

        def session_override() -> Iterator[Session]:
            with Session(engine) as session:
                yield session

        app.dependency_overrides[get_session] = session_override
        app.dependency_overrides[get_settings] = lambda: Settings(demo_mode=is_demo_mode, _env_file=None)
        app.dependency_overrides[utc_now] = lambda: NOW
        return TestClient(app)

    return make


@pytest.fixture
def client(make_client: Callable[..., TestClient]) -> TestClient:
    return make_client()
