"""Builds, checks, saves and loads a restaurant's schedule. Everything is scoped to one restaurant."""

import logging
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime

from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, col, select

from app.domain.availability import Availability
from app.domain.demand import Weekday, demand_by_weekday_and_hour
from app.domain.satisfaction import satisfaction, team_satisfaction
from app.domain.scheduling import SlotInput, SolverResult, StaffInput, is_weekend_slot
from app.domain.staffing import ShiftHours, staffing_needs
from app.errors import Conflict, InternalError
from app.models import (
    Assignment,
    Schedule,
    ScheduleShortfall,
    StaffAvailability,
    StaffMember,
    StaffSatisfaction,
    Station,
)
from app.services.demand import visitor_events_for_restaurant
from app.services.staffing import shifts_for_restaurant, station_rules_for_restaurant

logger = logging.getLogger(__name__)

# What the solver is: staff, slots and availability in, a schedule out. A parameter so a test can swap it.
Solver = Callable[
    [Sequence[StaffInput], Sequence[SlotInput], Mapping[tuple[int, Weekday, int], Availability]], SolverResult
]


@dataclass(frozen=True)
class ScheduleData:
    schedule: Schedule
    shifts: list[ShiftHours]
    assignments: list[tuple[Assignment, StaffMember]]
    shortfalls: list[ScheduleShortfall]
    # Every staff member of the restaurant with their satisfaction (None: no preferred slots), then the team's.
    satisfaction: list[tuple[StaffMember, float | None]]
    team_satisfaction: float | None


@dataclass(frozen=True)
class _SolverInputs:
    staff_members: Sequence[StaffMember]
    staff: list[StaffInput]
    shifts: list[ShiftHours]
    slots: list[SlotInput]
    availability: dict[tuple[int, Weekday, int], Availability]


def _solver_inputs(session: Session, restaurant_id: int, now: datetime) -> _SolverInputs:
    """Everything the solver needs, every query filtered by `restaurant_id` (tenant isolation)."""
    staff_members = session.exec(select(StaffMember).where(StaffMember.restaurant_id == restaurant_id)).all()
    shifts = shifts_for_restaurant(session, restaurant_id)
    events = visitor_events_for_restaurant(session, restaurant_id, now)
    needs = staffing_needs(
        demand_by_weekday_and_hour(events), shifts, station_rules_for_restaurant(session, restaurant_id)
    )
    return _SolverInputs(
        staff_members=staff_members,
        staff=[
            StaffInput(id=m.id, station=m.station.value, weekly_limit=m.weekly_limit) for m in staff_members if m.id
        ],
        shifts=shifts,
        slots=[
            SlotInput(
                weekday=n.weekday,
                shift_id=n.shift.id,
                station=n.station,
                staffing_need=n.staffing_need,
                is_weekend=is_weekend_slot(n.weekday, n.shift.start_hour),
            )
            for n in needs
        ],
        availability={
            (row.staff_member_id, row.weekday, row.shift_id): row.status
            for row in session.exec(select(StaffAvailability).where(StaffAvailability.restaurant_id == restaurant_id))
        },
    )


def replace_schedule(
    session: Session, restaurant_id: int, week_start: date, now: datetime, solver: Solver
) -> ScheduleData:
    """Solve the week for this restaurant and save the result in place of any earlier schedule of that week.

    Tenant isolation: every input is loaded for `restaurant_id` only, and the solver output is checked before anything
    is written; a bad output is logged and raised, and nothing is saved.
    """
    inputs = _solver_inputs(session, restaurant_id, now)
    result = solver(inputs.staff, inputs.slots, inputs.availability)
    _check_solver_output(result, restaurant_id, {m.id for m in inputs.staff}, {s.id for s in inputs.shifts})

    existing = _find_schedule(session, restaurant_id, week_start)
    if existing is not None:
        session.delete(existing)  # its rows go with it (ON DELETE CASCADE)
        session.flush()
    scores = _scores(inputs.staff_members, result, inputs.availability)
    schedule = Schedule(
        restaurant_id=restaurant_id,
        week_start=week_start,
        generated_at=now,
        team_satisfaction=team_satisfaction(score for _, score in scores),
    )
    session.add(schedule)
    try:
        session.flush()  # assigns schedule.id
    except IntegrityError as error:
        # The only new row so far is the schedule, so its (restaurant, week) key is what failed: another request
        # saved this week after our lookup. Logged with ids only, so a different cause would still be visible.
        session.rollback()
        logger.warning(
            "schedule of this week saved concurrently, answering 409",
            extra={
                "restaurant_id": restaurant_id,
                "week_start": week_start.isoformat(),
                "cause": type(error.orig).__name__,
            },
        )
        raise Conflict() from error
    assert schedule.id is not None
    session.add_all(
        Assignment(
            restaurant_id=restaurant_id,
            schedule_id=schedule.id,
            staff_member_id=a.staff_member_id,
            shift_id=a.shift_id,
            weekday=a.weekday,
        )
        for a in result.assignments
    )
    session.add_all(
        ScheduleShortfall(
            restaurant_id=restaurant_id,
            schedule_id=schedule.id,
            weekday=s.weekday,
            shift_id=s.shift_id,
            station=Station(s.station),
            missing=s.missing,
        )
        for s in result.shortfalls
    )
    session.add_all(
        StaffSatisfaction(
            restaurant_id=restaurant_id, schedule_id=schedule.id, staff_member_id=_id_of(member), satisfaction=score
        )
        for member, score in scores
    )
    session.commit()
    return _load(session, schedule)


def _id_of(member: StaffMember) -> int:
    assert member.id is not None  # loaded from the database, so it has one
    return member.id


def _scores(
    staff_members: Sequence[StaffMember],
    result: SolverResult,
    availability: Mapping[tuple[int, Weekday, int], Availability],
) -> list[tuple[StaffMember, float | None]]:
    """Each staff member's satisfaction with the solver's result, judged against the preferences it was solved with."""
    preferred = {key for key, status in availability.items() if status == Availability.preferred}
    granted = {(a.staff_member_id, a.weekday, a.shift_id) for a in result.assignments} & preferred
    return [
        (
            member,
            satisfaction(
                granted=sum(1 for staff_id, _, _ in granted if staff_id == member.id),
                preferred_marked=sum(1 for staff_id, _, _ in preferred if staff_id == member.id),
                weekly_limit=member.weekly_limit,
            ),
        )
        for member in staff_members
    ]


def _check_solver_output(result: SolverResult, restaurant_id: int, staff_ids: set[int], shift_ids: set[int]) -> None:
    """Every assignment and shortfall must point at this restaurant's own staff members and shifts (tenant isolation
    checklist, point 4): otherwise fail loudly, never save."""
    foreign_staff = {a.staff_member_id for a in result.assignments} - staff_ids
    foreign_shifts = {a.shift_id for a in result.assignments} | {s.shift_id for s in result.shortfalls}
    foreign_shifts -= shift_ids
    if foreign_staff or foreign_shifts:
        # Ids only, no names: they are enough to find the bug and carry no personal data.
        logger.error(
            "solver output references another restaurant's data, nothing saved",
            extra={
                "restaurant_id": restaurant_id,
                "foreign_staff_member_ids": sorted(foreign_staff),
                "foreign_shift_ids": sorted(foreign_shifts),
            },
        )
        raise InternalError()


def _find_schedule(session: Session, restaurant_id: int, week_start: date) -> Schedule | None:
    return session.exec(
        select(Schedule).where(Schedule.restaurant_id == restaurant_id, Schedule.week_start == week_start)
    ).first()


def _by_slot(row: tuple[Assignment, StaffMember]) -> tuple[int, int, int]:
    assignment, member = row
    return (list(Weekday).index(assignment.weekday), assignment.shift_id, member.id or 0)


def _shortfall_order(shortfall: ScheduleShortfall) -> tuple[int, int, int]:
    return (list(Weekday).index(shortfall.weekday), shortfall.shift_id, list(Station).index(shortfall.station))


def load_schedule(session: Session, restaurant_id: int, week_start: date) -> ScheduleData | None:
    """The restaurant's schedule of that week, or None. Another restaurant's schedule is never found."""
    schedule = _find_schedule(session, restaurant_id, week_start)
    return None if schedule is None else _load(session, schedule)


def _load(session: Session, schedule: Schedule) -> ScheduleData:
    """The rows of one schedule, every query also filtered by the schedule's own restaurant."""
    restaurant_id = schedule.restaurant_id
    rows = session.exec(
        select(Assignment, StaffMember)
        .join(StaffMember, col(StaffMember.id) == col(Assignment.staff_member_id))
        .where(
            Assignment.schedule_id == schedule.id,
            Assignment.restaurant_id == restaurant_id,
            StaffMember.restaurant_id == restaurant_id,
        )
    ).all()
    shortfalls = session.exec(
        select(ScheduleShortfall).where(
            ScheduleShortfall.schedule_id == schedule.id, ScheduleShortfall.restaurant_id == restaurant_id
        )
    ).all()
    saved_scores = session.exec(
        select(StaffSatisfaction, StaffMember)
        .join(StaffMember, col(StaffMember.id) == col(StaffSatisfaction.staff_member_id))
        .where(
            StaffSatisfaction.schedule_id == schedule.id,
            StaffSatisfaction.restaurant_id == restaurant_id,
            StaffMember.restaurant_id == restaurant_id,
        )
        .order_by(col(StaffMember.id))
    ).all()
    return ScheduleData(
        schedule=schedule,
        shifts=shifts_for_restaurant(session, restaurant_id),
        assignments=sorted(rows, key=_by_slot),
        shortfalls=sorted(shortfalls, key=_shortfall_order),
        satisfaction=[(member, saved.satisfaction) for saved, member in saved_scores],
        team_satisfaction=schedule.team_satisfaction,
    )


@dataclass(frozen=True)
class MyScheduleData:
    schedule: Schedule
    shifts: list[ShiftHours]
    assignments: list[tuple[Assignment, StaffMember]]


def load_my_schedule(
    session: Session, restaurant_id: int, staff_member_id: int, week_start: date
) -> MyScheduleData | None:
    """One staff member's assignments in their restaurant's schedule of that week, or None when there is no schedule.

    Only that staff member's own rows are read; every query is scoped to the restaurant as well.
    """
    schedule = _find_schedule(session, restaurant_id, week_start)
    if schedule is None:
        return None
    rows = session.exec(
        select(Assignment, StaffMember)
        .join(StaffMember, col(StaffMember.id) == col(Assignment.staff_member_id))
        .where(
            Assignment.schedule_id == schedule.id,
            Assignment.restaurant_id == restaurant_id,
            Assignment.staff_member_id == staff_member_id,
            StaffMember.restaurant_id == restaurant_id,
        )
    ).all()
    return MyScheduleData(
        schedule=schedule,
        shifts=shifts_for_restaurant(session, restaurant_id),
        assignments=sorted(rows, key=_by_slot),
    )
