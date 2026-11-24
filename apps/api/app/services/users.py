"""Loads users and their restaurant."""

from collections.abc import Sequence

from sqlmodel import Session, select

from app.models import Restaurant, StaffMember, User


def restaurant_of(session: Session, user: User) -> Restaurant:
    """The user's own restaurant; it always exists (foreign key)."""
    return session.exec(select(Restaurant).where(Restaurant.id == user.restaurant_id)).one()


def my_staff_member_and_restaurant(
    session: Session, restaurant_id: int, staff_member_id: int
) -> tuple[StaffMember, Restaurant]:
    """A worker's own staff member and restaurant, both from the token; it always exists (`current_worker_identity`)."""
    row = session.exec(
        select(StaffMember, Restaurant)
        .join(Restaurant)
        .where(StaffMember.id == staff_member_id, StaffMember.restaurant_id == restaurant_id)
    ).one()
    return row[0], row[1]


def demo_users(session: Session) -> Sequence[tuple[User, Restaurant]]:
    """Every user of every restaurant, for the demo switcher. Not tenant-scoped on purpose: only DEMO_MODE calls it."""
    return session.exec(select(User, Restaurant).join(Restaurant).order_by(Restaurant.name, User.role, User.name)).all()
