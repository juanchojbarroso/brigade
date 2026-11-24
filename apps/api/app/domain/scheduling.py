"""The schedule solver: places staff members in slots. Pure: no DB, no FastAPI, no clock.

Callers pass one restaurant's staff, slots and availability: tenancy is filtered before this runs, and the solver
knows nothing about it.

Hard rules: never place a staff member in a slot they are unavailable for (missing availability counts as
unavailable), never above their weekly limit, at most one shift per day, never above a slot's staffing need, and only
at their own station. Coverage is near-hard: a shortfall is allowed but heavily penalised, and always reported, so
the solver always returns a schedule.
"""

from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from ortools.sat.python import cp_model

from app.domain.availability import Availability
from app.domain.demand import Weekday

# The solver stops after this long and returns the best schedule it has.
SOLVER_TIME_LIMIT_SECONDS = 10.0
# One worker and a fixed seed, so the same input always gives the same schedule: regenerating does not shuffle it.
SOLVER_WORKER_COUNT = 1
SOLVER_RANDOM_SEED = 0
# What one missing staff member costs. Large, so coverage wins over any soft goal added later.
SHORTFALL_PENALTY = 1000


@dataclass(frozen=True)
class StaffInput:
    id: int
    station: str
    weekly_limit: int  # most shifts per week


@dataclass(frozen=True)
class SlotInput:
    """One shift on one weekday at one station, with the staff members it needs."""

    weekday: Weekday
    shift_id: int
    station: str
    staffing_need: int


@dataclass(frozen=True)
class AssignmentResult:
    staff_member_id: int
    weekday: Weekday
    shift_id: int


@dataclass(frozen=True)
class ShortfallResult:
    """Staffing need the schedule could not cover in one slot and station."""

    weekday: Weekday
    shift_id: int
    station: str
    missing: int


@dataclass(frozen=True)
class SolverResult:
    assignments: list[AssignmentResult]
    shortfalls: list[ShortfallResult]


class SolverError(Exception):
    """The solver ended without any schedule. Every slot empty is always feasible, so this means a bug."""


def solve_schedule(
    staff: Sequence[StaffInput],
    slots: Sequence[SlotInput],
    availability: Mapping[tuple[int, Weekday, int], Availability],
) -> SolverResult:
    """The schedule that covers the most staffing need within the hard rules."""
    model = cp_model.CpModel()
    placed: dict[tuple[int, Weekday, int], cp_model.IntVar] = {}
    for member in staff:
        for slot in slots:
            key = (member.id, slot.weekday, slot.shift_id)
            is_possible = slot.station == member.station and (
                availability.get(key, Availability.unavailable) != Availability.unavailable
            )
            if is_possible:
                placed[key] = model.new_bool_var(f"staff{member.id}_{slot.weekday}_{slot.shift_id}")

    for member in staff:
        member_vars = [var for (staff_id, _, _), var in placed.items() if staff_id == member.id]
        model.add(sum(member_vars) <= member.weekly_limit)
        by_weekday: defaultdict[Weekday, list[cp_model.IntVar]] = defaultdict(list)
        for (staff_id, weekday, _), var in placed.items():
            if staff_id == member.id:
                by_weekday[weekday].append(var)
        for day_vars in by_weekday.values():
            model.add(sum(day_vars) <= 1)

    station_of = {member.id: member.station for member in staff}
    covered = []
    for slot in slots:
        slot_vars = [
            var
            for (staff_id, weekday, shift_id), var in placed.items()
            if weekday == slot.weekday and shift_id == slot.shift_id and station_of[staff_id] == slot.station
        ]
        model.add(sum(slot_vars) <= slot.staffing_need)
        covered.append(sum(slot_vars))

    # Total need minus what is covered, so minimising it maximises coverage.
    model.minimize(SHORTFALL_PENALTY * (sum(slot.staffing_need for slot in slots) - sum(covered)))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = SOLVER_TIME_LIMIT_SECONDS
    solver.parameters.num_workers = SOLVER_WORKER_COUNT
    solver.parameters.random_seed = SOLVER_RANDOM_SEED
    status = solver.solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        raise SolverError(f"no schedule: solver status {solver.status_name(status)}")

    assignments = [
        AssignmentResult(staff_member_id=staff_id, weekday=weekday, shift_id=shift_id)
        for (staff_id, weekday, shift_id), var in placed.items()
        if solver.value(var)
    ]
    assignments.sort(key=lambda a: (list(Weekday).index(a.weekday), a.shift_id, a.staff_member_id))

    assigned_per_slot: defaultdict[tuple[Weekday, int, str], int] = defaultdict(int)
    for assignment in assignments:
        station = station_of[assignment.staff_member_id]
        assigned_per_slot[(assignment.weekday, assignment.shift_id, station)] += 1
    shortfalls = [
        ShortfallResult(weekday=slot.weekday, shift_id=slot.shift_id, station=slot.station, missing=missing)
        for slot in slots
        if (missing := slot.staffing_need - assigned_per_slot[(slot.weekday, slot.shift_id, slot.station)]) > 0
    ]
    return SolverResult(assignments=assignments, shortfalls=shortfalls)
