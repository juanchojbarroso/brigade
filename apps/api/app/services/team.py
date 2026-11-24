"""Loads a restaurant's staff members. Everything is scoped to one restaurant."""

from collections.abc import Sequence

from sqlmodel import Session, select

from app.models import StaffMember


def staff_members_for_restaurant(session: Session, restaurant_id: int) -> Sequence[StaffMember]:
    """This restaurant's staff members, by station then name."""
    return session.exec(
        select(StaffMember)
        .where(StaffMember.restaurant_id == restaurant_id)
        .order_by(StaffMember.station, StaffMember.name)
    ).all()


def owned_staff_member(session: Session, restaurant_id: int, staff_member_id: int) -> StaffMember | None:
    """The staff member, only if it belongs to this restaurant (X-TEN-02)."""
    return session.exec(
        select(StaffMember).where(StaffMember.id == staff_member_id, StaffMember.restaurant_id == restaurant_id)
    ).first()
