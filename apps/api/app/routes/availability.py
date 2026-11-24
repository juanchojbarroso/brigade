from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlmodel import Session

from app.auth import CurrentWorkerIdentity
from app.db import get_session
from app.domain.availability import Availability
from app.domain.demand import HOURS_PER_DAY, Weekday
from app.errors import ErrorResponse
from app.routes.team import ShiftPublic
from app.services.availability import (
    AvailabilityData,
    AvailabilitySlot,
    load_availability,
    replace_availability,
)

router = APIRouter(tags=["availability"])

# A week has seven days; shifts are time blocks of a day, so there are never more than HOURS_PER_DAY of them.
MAX_SLOTS = len(Weekday) * HOURS_PER_DAY


class AvailabilitySlotPublic(BaseModel):
    """The caller's answer for one slot: a weekday and a shift."""

    weekday: Weekday
    shift_id: int
    status: Availability


class MyAvailabilityPublic(BaseModel):
    """The caller's standing availability: every weekday and shift, repeating every week until changed."""

    shifts: list[ShiftPublic]
    slots: list[AvailabilitySlotPublic]


class AvailabilitySlotRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    weekday: Weekday
    shift_id: int
    status: Availability


class ReplaceAvailabilityRequest(BaseModel):
    """The caller's whole availability. Restaurant and staff member come from the token: any other field is a 422."""

    model_config = ConfigDict(extra="forbid")

    slots: list[AvailabilitySlotRequest] = Field(max_length=MAX_SLOTS, description="Slots left out are unavailable.")

    @model_validator(mode="after")
    def _no_slot_twice(self) -> "ReplaceAvailabilityRequest":
        # The message never includes the values (the 422 handler would echo them).
        keys = [(slot.weekday, slot.shift_id) for slot in self.slots]
        if len(keys) != len(set(keys)):
            raise ValueError("a slot can only be answered once")
        return self


SessionDep = Annotated[Session, Depends(get_session)]


def _to_public(data: AvailabilityData) -> MyAvailabilityPublic:
    return MyAvailabilityPublic(
        shifts=[ShiftPublic.model_validate(shift, from_attributes=True) for shift in data.shifts],
        slots=[AvailabilitySlotPublic(weekday=s.weekday, shift_id=s.shift_id, status=s.status) for s in data.slots],
    )


@router.get(
    "/me/availability",
    responses={
        401: {"model": ErrorResponse, "description": "No valid token (`unauthenticated`)"},
        403: {"model": ErrorResponse, "description": "The caller is not a worker (`forbidden`)"},
    },
)
def get_my_availability(worker: CurrentWorkerIdentity, session: SessionDep) -> MyAvailabilityPublic:
    """The caller's availability for every weekday and shift. Slots never answered are unavailable. Worker only."""
    return _to_public(load_availability(session, worker.restaurant_id, worker.staff_member_id))


@router.put(
    "/me/availability",
    responses={
        401: {"model": ErrorResponse, "description": "No valid token (`unauthenticated`)"},
        403: {"model": ErrorResponse, "description": "The caller is not a worker (`forbidden`)"},
    },
)
def replace_my_availability(
    body: ReplaceAvailabilityRequest, worker: CurrentWorkerIdentity, session: SessionDep
) -> MyAvailabilityPublic:
    """Replace the caller's whole availability. Slots left out become unavailable. Worker only."""
    slots = [AvailabilitySlot(s.weekday, s.shift_id, s.status) for s in body.slots]
    return _to_public(replace_availability(session, worker.restaurant_id, worker.staff_member_id, slots))
