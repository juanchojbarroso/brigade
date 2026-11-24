"""Reads and replaces one staff member's availability. Everything is scoped to the caller's restaurant."""

from collections.abc import Sequence
from dataclasses import dataclass

from sqlmodel import Session, col, delete, select

from app.domain.availability import Availability
from app.domain.demand import Weekday
from app.errors import InvalidRequest
from app.models import Shift, StaffAvailability
from app.services.staffing import shifts_for_restaurant


@dataclass(frozen=True)
class AvailabilitySlot:
    weekday: Weekday
    shift_id: int
    status: Availability


@dataclass(frozen=True)
class AvailabilityData:
    shifts: list[Shift]
    slots: list[AvailabilitySlot]  # every weekday and shift, a slot never answered is unavailable


def load_availability(session: Session, restaurant_id: int, staff_member_id: int) -> AvailabilityData:
    """The whole week for one staff member. A slot with no stored answer is unavailable (X-SEC-05)."""
    shifts = shifts_for_restaurant(session, restaurant_id)
    stored = {
        (row.weekday, row.shift_id): row.status
        for row in session.exec(
            select(StaffAvailability).where(
                StaffAvailability.restaurant_id == restaurant_id,
                StaffAvailability.staff_member_id == staff_member_id,
            )
        )
    }
    slots = [
        AvailabilitySlot(weekday, shift.id, stored.get((weekday, shift.id), Availability.unavailable))
        for weekday in Weekday
        for shift in shifts
        if shift.id is not None
    ]
    return AvailabilityData(shifts=shifts, slots=slots)


def replace_availability(
    session: Session, restaurant_id: int, staff_member_id: int, slots: Sequence[AvailabilitySlot]
) -> AvailabilityData:
    """Replace the staff member's whole availability with `slots`; slots left out are unavailable.

    Every shift must belong to the caller's restaurant, otherwise nothing is changed.
    """
    own_shift_ids = {shift.id for shift in shifts_for_restaurant(session, restaurant_id)}
    if any(slot.shift_id not in own_shift_ids for slot in slots):
        raise InvalidRequest()
    session.exec(
        delete(StaffAvailability).where(
            col(StaffAvailability.restaurant_id) == restaurant_id,
            col(StaffAvailability.staff_member_id) == staff_member_id,
        )
    )
    session.add_all(
        StaffAvailability(
            restaurant_id=restaurant_id,
            staff_member_id=staff_member_id,
            weekday=slot.weekday,
            shift_id=slot.shift_id,
            status=slot.status,
        )
        for slot in slots
    )
    session.commit()
    return load_availability(session, restaurant_id, staff_member_id)
