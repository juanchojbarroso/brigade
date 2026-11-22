"""DB tables. Never returned from endpoints directly: routes map them to schemas [FA-DB-01]."""

from enum import StrEnum

from sqlmodel import Field, SQLModel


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
