from datetime import date, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, status
from pydantic import AfterValidator, BaseModel, ConfigDict, Field
from sqlmodel import Session

from app.auth import CurrentManager, CurrentWorker
from app.clock import utc_now
from app.db import get_session
from app.domain.demand import Weekday
from app.domain.scheduling import solve_schedule
from app.errors import ErrorResponse, Forbidden, NotFound
from app.models import Station
from app.routes.team import ShiftPublic
from app.services.schedule import ScheduleData, Solver, load_my_schedule, load_schedule, replace_schedule

router = APIRouter(tags=["schedule"])

MONDAY = 0  # `date.weekday()` of a Monday


def _require_monday(value: date) -> date:
    # The message never includes the value (the 422 handler would echo it).
    if value.weekday() != MONDAY:
        raise ValueError("week_start must be a Monday")
    return value


# A week is identified by its Monday, so one week can only ever have one schedule.
WeekStart = Annotated[date, AfterValidator(_require_monday)]


class GenerateScheduleRequest(BaseModel):
    """The tenant comes from the token: any other field, `restaurant_id` included, is a 422."""

    model_config = ConfigDict(extra="forbid")

    week_start: WeekStart = Field(description="The Monday of the week.")


class ScheduleStaffMemberPublic(BaseModel):
    id: int
    name: str
    station: Station


class AssignmentPublic(BaseModel):
    """One staff member placed in one slot, at their own station."""

    weekday: Weekday
    shift_id: int
    staff_member: ScheduleStaffMemberPublic


class ShortfallPublic(BaseModel):
    """Staffing need the schedule could not cover in one slot and station."""

    weekday: Weekday
    shift_id: int
    station: Station
    missing: int = Field(ge=1, description="How many more staff members the slot needs.")


class StaffSatisfactionPublic(BaseModel):
    staff_member: ScheduleStaffMemberPublic
    satisfaction: float | None = Field(
        ge=0,
        le=1,
        description="Preferred slots granted ÷ min(preferred slots marked, weekly limit). Null: no preferred slots.",
    )


class SchedulePublic(BaseModel):
    """One restaurant's schedule for one week. Slots with no shortfall are fully covered."""

    week_start: date
    generated_at: datetime
    shifts: list[ShiftPublic]
    assignments: list[AssignmentPublic]
    shortfalls: list[ShortfallPublic]
    satisfaction: list[StaffSatisfactionPublic] = Field(description="Every staff member of the restaurant.")
    team_satisfaction: float | None = Field(
        ge=0, le=1, description="The average of the staff members who have a score. Null when nobody does."
    )


def get_solver() -> Solver:
    """The solver the routes use; a dependency so a test can replace it."""
    return solve_schedule


def _to_public(data: ScheduleData) -> SchedulePublic:
    return SchedulePublic(
        week_start=data.schedule.week_start,
        generated_at=data.schedule.generated_at,
        shifts=[ShiftPublic.model_validate(shift, from_attributes=True) for shift in data.shifts],
        assignments=[
            AssignmentPublic(
                weekday=assignment.weekday,
                shift_id=assignment.shift_id,
                staff_member=ScheduleStaffMemberPublic.model_validate(staff_member, from_attributes=True),
            )
            for assignment, staff_member in data.assignments
        ],
        shortfalls=[ShortfallPublic.model_validate(s, from_attributes=True) for s in data.shortfalls],
        satisfaction=[
            StaffSatisfactionPublic(
                staff_member=ScheduleStaffMemberPublic.model_validate(member, from_attributes=True), satisfaction=score
            )
            for member, score in data.satisfaction
        ],
        team_satisfaction=data.team_satisfaction,
    )


@router.post(
    "/schedules",
    status_code=status.HTTP_201_CREATED,
    responses={
        401: {"model": ErrorResponse, "description": "No valid token (`unauthenticated`)"},
        403: {"model": ErrorResponse, "description": "The caller is not a manager (`forbidden`)"},
    },
)
def generate_schedule(
    body: GenerateScheduleRequest,
    manager: CurrentManager,
    session: Annotated[Session, Depends(get_session)],
    now: Annotated[datetime, Depends(utc_now)],
    solver: Annotated[Solver, Depends(get_solver)],
) -> SchedulePublic:
    """Solve the week for the caller's restaurant. Generating again replaces that week's schedule. Manager only."""
    return _to_public(replace_schedule(session, manager.restaurant_id, body.week_start, now, solver))


@router.get(
    "/schedules/{week_start}",
    responses={
        401: {"model": ErrorResponse, "description": "No valid token (`unauthenticated`)"},
        403: {"model": ErrorResponse, "description": "The caller is not a manager (`forbidden`)"},
        404: {"model": ErrorResponse, "description": "The caller's restaurant has no schedule for that week"},
    },
)
def get_schedule(
    week_start: WeekStart, manager: CurrentManager, session: Annotated[Session, Depends(get_session)]
) -> SchedulePublic:
    """The caller's restaurant's schedule of the week that starts on `week_start` (a Monday). Manager only."""
    data = load_schedule(session, manager.restaurant_id, week_start)
    if data is None:
        raise NotFound()
    return _to_public(data)


class MyAssignmentPublic(BaseModel):
    """One of the caller's own shifts: the day, the shift and the station they work."""

    weekday: Weekday
    shift_id: int
    station: Station


class MySchedulePublic(BaseModel):
    """The caller's own assignments in their restaurant's schedule of one week. Nobody else's data."""

    week_start: date
    generated_at: datetime
    shifts: list[ShiftPublic]
    assignments: list[MyAssignmentPublic]


@router.get(
    "/me/schedule/{week_start}",
    responses={
        401: {"model": ErrorResponse, "description": "No valid token (`unauthenticated`)"},
        403: {"model": ErrorResponse, "description": "The caller is not a worker (`forbidden`)"},
        404: {"model": ErrorResponse, "description": "The caller's restaurant has no schedule for that week"},
    },
)
def get_my_schedule(
    week_start: WeekStart, worker: CurrentWorker, session: Annotated[Session, Depends(get_session)]
) -> MySchedulePublic:
    """The caller's own assignments of the week that starts on `week_start` (a Monday). Worker only."""
    # A worker is exactly one staff member (a database check); if that ever fails, refuse rather than guess (X-SEC-05).
    if worker.staff_member_id is None:
        raise Forbidden()
    data = load_my_schedule(session, worker.restaurant_id, worker.staff_member_id, week_start)
    if data is None:
        raise NotFound()
    return MySchedulePublic(
        week_start=data.schedule.week_start,
        generated_at=data.schedule.generated_at,
        shifts=[ShiftPublic.model_validate(shift, from_attributes=True) for shift in data.shifts],
        assignments=[
            MyAssignmentPublic(weekday=a.weekday, shift_id=a.shift_id, station=member.station)
            for a, member in data.assignments
        ],
    )
