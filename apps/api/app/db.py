import sqlite3
from collections.abc import Iterator
from typing import Any

from fastapi import Request
from sqlalchemy import Engine, event
from sqlmodel import Session, create_engine


@event.listens_for(Engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection: Any, _record: Any) -> None:
    # SQLite ignores foreign keys unless asked, per connection; tenant links (User → StaffMember) rely on them.
    if isinstance(dbapi_connection, sqlite3.Connection):
        dbapi_connection.execute("PRAGMA foreign_keys = ON")


def make_engine(url: str) -> Engine:
    # SQLite connections are used from FastAPI's threadpool, so allow cross-thread use.
    return create_engine(url, connect_args={"check_same_thread": False} if url.startswith("sqlite") else {})


def get_session(request: Request) -> Iterator[Session]:
    """FastAPI dependency: one session per request, on the engine `create_app` built from its settings."""
    with Session(request.app.state.engine) as session:
        yield session
