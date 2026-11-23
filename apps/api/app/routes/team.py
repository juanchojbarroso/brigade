from typing import Annotated, Any

from fastapi import APIRouter, Depends, Path
from pydantic import BaseModel
from sqlmodel import Session, select

from app.auth import CurrentManager
from app.db import get_session
from app.errors import ErrorResponse, NotFound
from app.models import Shift, StaffMember, Station

MANAGER_ONLY_RESPONSES: dict[int | str, dict[str, Any]] = {
    401: {"model": ErrorResponse, "description": "No valid token"},
    403: {"model": ErrorResponse, "description": "The caller is not a manager"},
}

# Manager-only: the restaurant is always the manager's own (`current_manager` → `current_user`), never from the request.
router = APIRouter(tags=["team"], responses=MANAGER_ONLY_RESPONSES)

SessionDep = Annotated[Session, Depends(get_session)]
# Largest id SQLite can bind; a bigger one would be a 500, not a 422.
MAX_ID = 2**63 - 1


class StaffMemberPublic(BaseModel):
    id: int
    name: str
    station: Station
    weekly_limit: int


class StaffMembersPublic(BaseModel):
    data: list[StaffMemberPublic]
    count: int


class ShiftPublic(BaseModel):
    id: int
    name: str
    start_hour: int
    end_hour: int


class ShiftsPublic(BaseModel):
    data: list[ShiftPublic]
    count: int


def get_owned_staff_member(
    staff_member_id: Annotated[int, Path(ge=1, le=MAX_ID)], manager: CurrentManager, session: SessionDep
) -> StaffMember:
    """The staff member, only if it is the caller's restaurant's; another restaurant's is a 404 so ids don't leak."""
    staff_member = session.exec(
        select(StaffMember).where(StaffMember.id == staff_member_id, StaffMember.restaurant_id == manager.restaurant_id)
    ).first()
    if staff_member is None:
        raise NotFound()
    return staff_member


# shortcut: no limit/offset (X-PAG-01) on these lists; a restaurant has a handful of staff and two shifts.
@router.get("/staff-members")
def list_staff_members(manager: CurrentManager, session: SessionDep) -> StaffMembersPublic:
    rows = session.exec(
        select(StaffMember)
        .where(StaffMember.restaurant_id == manager.restaurant_id)
        .order_by(StaffMember.station, StaffMember.name)
    ).all()
    data = [StaffMemberPublic.model_validate(row, from_attributes=True) for row in rows]
    return StaffMembersPublic(data=data, count=len(data))


@router.get(
    "/staff-members/{staff_member_id}",
    responses={404: {"model": ErrorResponse, "description": "No such staff member in the caller's restaurant"}},
)
def get_staff_member(
    staff_member: Annotated[StaffMember, Depends(get_owned_staff_member)],
) -> StaffMemberPublic:
    return StaffMemberPublic.model_validate(staff_member, from_attributes=True)


@router.get("/shifts")
def list_shifts(manager: CurrentManager, session: SessionDep) -> ShiftsPublic:
    rows = session.exec(
        select(Shift).where(Shift.restaurant_id == manager.restaurant_id).order_by(Shift.start_hour)
    ).all()
    data = [ShiftPublic.model_validate(row, from_attributes=True) for row in rows]
    return ShiftsPublic(data=data, count=len(data))
