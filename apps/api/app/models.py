"""DB tables. Never returned from endpoints directly: routes map them to schemas [FA-DB-01]."""

from datetime import UTC, date, datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, Column, DateTime, Dialect, ForeignKeyConstraint, TypeDecorator, UniqueConstraint
from sqlmodel import Field, SQLModel

from app.domain.availability import Availability
from app.domain.demand import VisitorEventKind, Weekday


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


class Station(StrEnum):
    kitchen = "kitchen"
    floor = "floor"


class Restaurant(SQLModel, table=True):
    """The tenant."""

    id: int | None = Field(default=None, primary_key=True)
    name: str


class StaffMember(SQLModel, table=True):
    """A person the schedule can place in slots. Separate from `User`: may exist before they have one."""

    # Target of User's composite foreign key, so a user can only link to a staff member of their own restaurant.
    __table_args__ = (
        UniqueConstraint("id", "restaurant_id"),
        CheckConstraint("weekly_limit >= 0", name="weekly_limit_not_negative"),
    )

    id: int | None = Field(default=None, primary_key=True)
    restaurant_id: int = Field(foreign_key="restaurant.id", index=True)
    name: str
    station: Station
    weekly_limit: int  # most shifts per week


class Shift(SQLModel, table=True):
    """A named time block the restaurant runs, e.g. lunch 11–16. Hours are local, 0–24."""

    __table_args__ = (
        # Target of the composite foreign keys of availability and schedules, so they cannot cross restaurants.
        UniqueConstraint("id", "restaurant_id"),
        CheckConstraint("0 <= start_hour AND start_hour < end_hour AND end_hour <= 24", name="shift_hours"),
    )

    id: int | None = Field(default=None, primary_key=True)
    restaurant_id: int = Field(foreign_key="restaurant.id", index=True)
    name: str
    start_hour: int
    end_hour: int


class StationCapacity(SQLModel, table=True):
    """What a restaurant sets for one station: its station capacity and the cap on the staffing need. Seeded, not
    editable in the app."""

    __tablename__ = "station_capacity"
    __table_args__ = (
        UniqueConstraint("restaurant_id", "station"),
        CheckConstraint("capacity >= 1", name="station_capacity_positive"),
        CheckConstraint("staffing_need_cap >= 1", name="staffing_need_cap_positive"),
    )

    id: int | None = Field(default=None, primary_key=True)
    restaurant_id: int = Field(foreign_key="restaurant.id", index=True)
    station: Station
    capacity: int  # demand one staff member at this station can handle
    staffing_need_cap: int  # most staff members the station ever needs in one slot


class User(SQLModel, table=True):
    """Someone who can sign in: one role, one restaurant. A worker is exactly one staff member; a manager is none."""

    __table_args__ = (
        # Composite: the linked staff member must belong to the user's restaurant (cross-tenant link impossible).
        ForeignKeyConstraint(["staff_member_id", "restaurant_id"], ["staffmember.id", "staffmember.restaurant_id"]),
        CheckConstraint("(role = 'worker') = (staff_member_id IS NOT NULL)", name="worker_has_staff_member"),
    )

    id: int | None = Field(default=None, primary_key=True)
    name: str
    role: Role
    restaurant_id: int = Field(foreign_key="restaurant.id", index=True)
    staff_member_id: int | None = Field(default=None, unique=True)
    # Stands in for real login in the MVP; only accepted with DEMO_MODE on. Never logged [X-SEC-01].
    demo_token: str = Field(unique=True, index=True)


class VisitorEvent(SQLModel, table=True):
    """One signal from a restaurant's website: a visit, a menu view or a reservation click."""

    __tablename__ = "visitor_event"

    id: int | None = Field(default=None, primary_key=True)
    restaurant_id: int = Field(foreign_key="restaurant.id", index=True)
    kind: VisitorEventKind
    occurred_at: datetime = Field(sa_column=Column(UTCDateTime(), nullable=False))


class StaffAvailability(SQLModel, table=True):
    """A staff member's standing answer for one slot (weekday and shift). A missing row means unavailable."""

    __tablename__ = "staff_availability"
    __table_args__ = (
        UniqueConstraint("staff_member_id", "weekday", "shift_id"),
        # Composite: the staff member and the shift must both belong to `restaurant_id`.
        ForeignKeyConstraint(["staff_member_id", "restaurant_id"], ["staffmember.id", "staffmember.restaurant_id"]),
        ForeignKeyConstraint(["shift_id", "restaurant_id"], ["shift.id", "shift.restaurant_id"]),
    )

    id: int | None = Field(default=None, primary_key=True)
    restaurant_id: int = Field(foreign_key="restaurant.id", index=True)
    staff_member_id: int
    weekday: Weekday
    shift_id: int
    status: Availability


class Schedule(SQLModel, table=True):
    """The assignments of one restaurant for one week (`week_start` is its Monday). One per restaurant and week."""

    __table_args__ = (
        UniqueConstraint("restaurant_id", "week_start"),
        UniqueConstraint("id", "restaurant_id"),  # target of the composite foreign keys below
    )

    id: int | None = Field(default=None, primary_key=True)
    restaurant_id: int = Field(foreign_key="restaurant.id", index=True)
    week_start: date
    generated_at: datetime = Field(sa_column=Column(UTCDateTime(), nullable=False))
    # Saved when the schedule is generated, like each staff member's score: later availability edits do not move them.
    team_satisfaction: float | None = None


class StaffSatisfaction(SQLModel, table=True):
    """One staff member's satisfaction with one schedule, as it was when generated. `satisfaction` None: no preferred
    slots, so no score."""

    __tablename__ = "staff_satisfaction"
    __table_args__ = (
        UniqueConstraint("schedule_id", "staff_member_id"),
        CheckConstraint("satisfaction IS NULL OR (satisfaction >= 0 AND satisfaction <= 1)", name="satisfaction_range"),
        ForeignKeyConstraint(
            ["schedule_id", "restaurant_id"], ["schedule.id", "schedule.restaurant_id"], ondelete="CASCADE"
        ),
        ForeignKeyConstraint(["staff_member_id", "restaurant_id"], ["staffmember.id", "staffmember.restaurant_id"]),
    )

    id: int | None = Field(default=None, primary_key=True)
    restaurant_id: int = Field(foreign_key="restaurant.id", index=True)
    schedule_id: int
    staff_member_id: int
    satisfaction: float | None = None


class Assignment(SQLModel, table=True):
    """One staff member placed in one slot. Staff member, shift and schedule all belong to `restaurant_id`."""

    __table_args__ = (
        UniqueConstraint("schedule_id", "staff_member_id", "weekday", "shift_id"),
        ForeignKeyConstraint(
            ["schedule_id", "restaurant_id"], ["schedule.id", "schedule.restaurant_id"], ondelete="CASCADE"
        ),
        ForeignKeyConstraint(["staff_member_id", "restaurant_id"], ["staffmember.id", "staffmember.restaurant_id"]),
        ForeignKeyConstraint(["shift_id", "restaurant_id"], ["shift.id", "shift.restaurant_id"]),
    )

    id: int | None = Field(default=None, primary_key=True)
    restaurant_id: int = Field(foreign_key="restaurant.id", index=True)
    schedule_id: int
    staff_member_id: int
    shift_id: int
    weekday: Weekday


class ScheduleShortfall(SQLModel, table=True):
    """Staffing need a schedule could not cover in one slot and station, as the solver reported it."""

    __tablename__ = "schedule_shortfall"
    __table_args__ = (
        UniqueConstraint("schedule_id", "weekday", "shift_id", "station"),
        CheckConstraint("missing >= 1", name="shortfall_missing_positive"),
        ForeignKeyConstraint(
            ["schedule_id", "restaurant_id"], ["schedule.id", "schedule.restaurant_id"], ondelete="CASCADE"
        ),
        ForeignKeyConstraint(["shift_id", "restaurant_id"], ["shift.id", "shift.restaurant_id"]),
    )

    id: int | None = Field(default=None, primary_key=True)
    restaurant_id: int = Field(foreign_key="restaurant.id", index=True)
    schedule_id: int
    weekday: Weekday
    shift_id: int
    station: Station
    missing: int
