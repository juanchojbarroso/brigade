"""DB tables. Never returned from endpoints directly: routes map them to schemas [FA-DB-01]."""

from datetime import UTC, datetime
from enum import StrEnum

from sqlalchemy import Column, DateTime, Dialect, TypeDecorator
from sqlmodel import Field, SQLModel

from app.domain.demand import VisitorEventKind


class UTCDateTime(TypeDecorator[datetime]):
    """Stores UTC; SQLite drops the offset, so it is re-attached on read (X-DATE-02, SQLite note)."""

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("naive datetime: pass a timezone-aware one")
        return value.astimezone(UTC)

    def process_result_value(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


class Role(StrEnum):
    manager = "manager"
    worker = "worker"


class Restaurant(SQLModel, table=True):
    """The tenant."""

    id: int | None = Field(default=None, primary_key=True)
    name: str


class User(SQLModel, table=True):
    """Someone who can sign in: one role, one restaurant.

    shortcut: no `staff_member_id` yet; it arrives with the StaffMember table in #8.
    """

    id: int | None = Field(default=None, primary_key=True)
    name: str
    role: Role
    restaurant_id: int = Field(foreign_key="restaurant.id", index=True)
    # Stands in for real login in the MVP; only accepted with DEMO_MODE on. Never logged [X-SEC-01].
    demo_token: str = Field(unique=True, index=True)


class VisitorEvent(SQLModel, table=True):
    """One signal from a restaurant's website: a visit, a menu view or a reservation click."""

    __tablename__ = "visitor_event"

    id: int | None = Field(default=None, primary_key=True)
    restaurant_id: int = Field(foreign_key="restaurant.id", index=True)
    kind: VisitorEventKind
    occurred_at: datetime = Field(sa_column=Column(UTCDateTime(), nullable=False))
