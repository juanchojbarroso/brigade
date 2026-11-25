"""The schedule solver: places staff members in slots. Pure: no DB, no FastAPI, no clock.

Callers pass one restaurant's staff, slots and availability: tenancy is filtered before this runs, and the solver
knows nothing about it.

Hard rules: never place a staff member in a slot they are unavailable for (missing availability counts as
unavailable), never above their weekly limit, at most one shift per day, never above a slot's staffing need, and only
at their own station. Coverage is near-hard: a shortfall is allowed but heavily penalised, and always reported, so the
solver always returns a schedule. After coverage come the soft goals: grant preferred slots, and spread the weekend
slots evenly across staff members.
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
# What one missing staff member costs. Large, so coverage wins over the soft goals: the most they can add up to in one
# restaurant's week stays well below it.
SHORTFALL_PENALTY = 1000
# Soft goals, in priority order: granting a preferred slot is worth more than shaving one slot off the busiest
# staff member's weekend.
PREFERRED_SLOT_REWARD = 10
WEEKEND_SPREAD_PENALTY = 5  # per weekend slot of each station's busiest staff member
# The weekend runs from Friday dinner to Sunday dinner: on Friday, only shifts that start from this hour count.
WEEKEND_FRIDAY_FROM_HOUR = 17


def is_weekend_slot(weekday: Weekday, shift_start_hour: int) -> bool:
    """Friday dinner to Sunday dinner: the busy, unpopular slots the schedule spreads across staff members."""
    if weekday == Weekday.friday:
        return shift_start_hour >= WEEKEND_FRIDAY_FROM_HOUR
    return weekday in (Weekday.saturday, Weekday.sunday)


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
    is_weekend: bool  # Friday dinner to Sunday dinner: the slots the weekend spread evens out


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
    """The schedule that covers the most staffing need within the hard rules.

    How it works, for a first read. CP-SAT (OR-Tools) is a constraint solver: we do not write the search ourselves.
    We describe the problem and the solver finds the best answer. The description has three parts:

    1. Variables: one yes/no question per (staff member, weekday, shift): "is this person placed in this slot?".
    2. Constraints: rules every answer must obey (the hard rules). A schedule that breaks one is never returned.
    3. Objective: one number to minimise, which scores how good a valid schedule is (shortfall, then soft goals).

    Then `solver.solve` searches, and we read the yes/no answers back into assignments and shortfalls.
    """
    model = cp_model.CpModel()

    # Step 1: variables. `placed[(staff_id, weekday, shift_id)]` is a boolean (0 or 1) the solver chooses.
    # We only create a variable when the placement is allowed at all: same station, and not unavailable (missing
    # availability counts as unavailable, X-SEC-05). No variable means "can never be placed", so those two hard
    # rules need no constraint, and the model stays smaller.
    placed: dict[tuple[int, Weekday, int], cp_model.IntVar] = {}
    for member in staff:
        for slot in slots:
            key = (member.id, slot.weekday, slot.shift_id)
            is_possible = slot.station == member.station and (
                availability.get(key, Availability.unavailable) != Availability.unavailable
            )
            if is_possible:
                placed[key] = model.new_bool_var(f"staff{member.id}_{slot.weekday}_{slot.shift_id}")

    # Step 2: hard rules per staff member. Adding booleans counts how many are 1, so `sum(vars) <= n` reads as
    # "at most n of these placements are chosen".
    for member in staff:
        # At most `weekly_limit` shifts in the week.
        member_vars = [var for (staff_id, _, _), var in placed.items() if staff_id == member.id]
        model.add(sum(member_vars) <= member.weekly_limit)
        # At most one shift per day: group this member's variables by weekday and cap each group at 1.
        by_weekday: defaultdict[Weekday, list[cp_model.IntVar]] = defaultdict(list)
        for (staff_id, weekday, _), var in placed.items():
            if staff_id == member.id:
                by_weekday[weekday].append(var)
        for day_vars in by_weekday.values():
            model.add(sum(day_vars) <= 1)

    # Hard rule per slot: never place more people than the slot needs. `covered` keeps, per slot, the expression
    # "how many people are placed here", so the objective below can reward coverage. Note we do not force
    # `== staffing_need`: if nobody is free, an exact rule would make the problem impossible. Instead a gap is
    # allowed and penalised (a shortfall), so the solver always returns a schedule.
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

    # Soft goal 1: the placements the staff member marked as preferred. The objective rewards each one chosen.
    preferred = [var for key, var in placed.items() if availability[key] == Availability.preferred]

    # Soft goal 2: fair weekends. The solver cannot minimise a `max(...)` directly, so we use a common trick: a helper
    # integer variable `busiest_weekend[station]` that must be >= every member's weekend count at that station.
    # Minimising the helper then pushes down the busiest member's count, which spreads the weekend out.
    # Per station, the weekend slots of its busiest staff member: pushing each down spreads the weekend evenly among the
    # people who can actually share it, so a thin station does not excuse an uneven one.
    weekend_keys = {(slot.weekday, slot.shift_id) for slot in slots if slot.is_weekend}
    busiest_weekend = {
        station: model.new_int_var(0, len(weekend_keys), f"busiest_weekend_{station}")
        for station in {member.station for member in staff}
    }
    for member in staff:
        member_weekend = [
            var
            for (staff_id, weekday, shift_id), var in placed.items()
            if staff_id == member.id and (weekday, shift_id) in weekend_keys
        ]
        model.add(sum(member_weekend) <= busiest_weekend[member.station])

    # Step 3: the objective, one number to minimise (lower is better). Three terms:
    #   + SHORTFALL_PENALTY per missing person (total need minus what is covered), so minimising it maximises coverage
    #   - PREFERRED_SLOT_REWARD per preferred slot granted (a minus sign turns a penalty into a reward)
    #   + WEEKEND_SPREAD_PENALTY per weekend slot of each station's busiest member
    # The weights set the priority: one missing person costs more than all soft goals together, so the soft goals
    # only break ties between schedules with the same coverage.
    model.minimize(
        SHORTFALL_PENALTY * (sum(slot.staffing_need for slot in slots) - sum(covered))
        - PREFERRED_SLOT_REWARD * sum(preferred)
        + WEEKEND_SPREAD_PENALTY * sum(busiest_weekend.values())
    )

    # Step 4: solve. The time limit caps the search; one worker and a fixed seed make the result deterministic.
    # OPTIMAL means proven best; FEASIBLE means the best found before the time limit. Both are valid schedules.
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = SOLVER_TIME_LIMIT_SECONDS
    solver.parameters.num_workers = SOLVER_WORKER_COUNT
    solver.parameters.random_seed = SOLVER_RANDOM_SEED
    status = solver.solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        raise SolverError(f"no schedule: solver status {solver.status_name(status)}")

    # Step 5: read the answer back. `solver.value(var)` is 1 when the solver placed that person in that slot.
    # Sorted by weekday, shift and staff member, so the output order is stable.
    assignments = [
        AssignmentResult(staff_member_id=staff_id, weekday=weekday, shift_id=shift_id)
        for (staff_id, weekday, shift_id), var in placed.items()
        if solver.value(var)
    ]
    assignments.sort(key=lambda a: (list(Weekday).index(a.weekday), a.shift_id, a.staff_member_id))

    # Shortfalls: per slot, the need minus the people actually placed. Only slots with a gap are reported.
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
