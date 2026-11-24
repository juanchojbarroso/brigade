"""The solver as a pure function: small hand-built teams, no database."""

import pytest

from app.domain.availability import Availability
from app.domain.demand import Weekday
from app.domain.scheduling import (
    SlotInput,
    SolverResult,
    StaffInput,
    solve_schedule,
)

MON, TUE, WED, THU, FRI = Weekday.monday, Weekday.tuesday, Weekday.wednesday, Weekday.thursday, Weekday.friday
SAT, SUN = Weekday.saturday, Weekday.sunday
LUNCH, DINNER = 1, 2
KITCHEN, FLOOR = "kitchen", "floor"


def _staff(staff_member_id: int, station: str = KITCHEN, weekly_limit: int = 5) -> StaffInput:
    return StaffInput(id=staff_member_id, station=station, weekly_limit=weekly_limit)


def _slot(
    weekday: Weekday, shift_id: int = LUNCH, station: str = KITCHEN, need: int = 1, is_weekend: bool = False
) -> SlotInput:
    return SlotInput(weekday=weekday, shift_id=shift_id, station=station, staffing_need=need, is_weekend=is_weekend)


def _available(staff_member_id: int, *slots: tuple[Weekday, int]) -> dict[tuple[int, Weekday, int], Availability]:
    return {(staff_member_id, weekday, shift_id): Availability.available for weekday, shift_id in slots}


def _placed(result: SolverResult) -> set[tuple[int, Weekday, int]]:
    return {(a.staff_member_id, a.weekday, a.shift_id) for a in result.assignments}


def _missing(result: SolverResult) -> dict[tuple[Weekday, int, str], int]:
    return {(s.weekday, s.shift_id, s.station): s.missing for s in result.shortfalls}


def test_never_assigns_a_slot_the_staff_member_is_unavailable_for() -> None:
    # Arrange
    availability = _available(1, (MON, LUNCH))
    availability[(1, TUE, LUNCH)] = Availability.unavailable

    # Act
    result = solve_schedule([_staff(1)], [_slot(MON), _slot(TUE)], availability)

    # Assert
    assert _placed(result) == {(1, MON, LUNCH)}


def test_missing_availability_counts_as_unavailable_so_nobody_is_placed_by_default() -> None:
    # Act
    result = solve_schedule([_staff(1)], [_slot(MON)], availability={})

    # Assert
    assert result.assignments == []
    assert _missing(result) == {(MON, LUNCH, KITCHEN): 1}


def test_never_places_a_staff_member_in_more_slots_than_their_weekly_limit() -> None:
    # Arrange
    slots = [_slot(MON), _slot(TUE), _slot(WED), _slot(THU)]
    availability = _available(1, (MON, LUNCH), (TUE, LUNCH), (WED, LUNCH), (THU, LUNCH))

    # Act
    result = solve_schedule([_staff(1, weekly_limit=2)], slots, availability)

    # Assert
    assert len(result.assignments) == 2
    assert sum(_missing(result).values()) == 2


def test_never_places_a_staff_member_in_two_shifts_on_the_same_day() -> None:
    # Arrange
    slots = [_slot(MON, LUNCH), _slot(MON, DINNER)]
    availability = _available(1, (MON, LUNCH), (MON, DINNER))

    # Act
    result = solve_schedule([_staff(1)], slots, availability)

    # Assert
    assert len(result.assignments) == 1
    assert sum(_missing(result).values()) == 1


def test_never_places_more_staff_members_in_a_slot_than_its_staffing_need() -> None:
    # Arrange
    availability = {**_available(1, (MON, LUNCH)), **_available(2, (MON, LUNCH)), **_available(3, (MON, LUNCH))}

    # Act
    result = solve_schedule([_staff(1), _staff(2), _staff(3)], [_slot(MON, need=2)], availability)

    # Assert
    assert len(result.assignments) == 2
    assert result.shortfalls == []


def test_only_places_a_staff_member_at_their_own_station() -> None:
    # Arrange
    availability = _available(1, (MON, LUNCH))

    # Act
    result = solve_schedule([_staff(1, station=KITCHEN)], [_slot(MON, station=FLOOR)], availability)

    # Assert
    assert result.assignments == []
    assert _missing(result) == {(MON, LUNCH, FLOOR): 1}


def test_reports_the_shortfall_per_slot_and_station_when_the_need_cannot_be_covered() -> None:
    # Arrange
    availability = _available(1, (MON, LUNCH))

    # Act
    result = solve_schedule([_staff(1)], [_slot(MON, need=3), _slot(TUE, need=1)], availability)

    # Assert
    assert _placed(result) == {(1, MON, LUNCH)}
    assert _missing(result) == {(MON, LUNCH, KITCHEN): 2, (TUE, LUNCH, KITCHEN): 1}


def test_a_fully_covered_slot_has_no_shortfall_entry() -> None:
    # Arrange
    availability = _available(1, (MON, LUNCH))

    # Act
    result = solve_schedule([_staff(1)], [_slot(MON)], availability)

    # Assert
    assert result.shortfalls == []


def test_covers_as_many_needs_as_possible_even_when_a_greedy_choice_would_cover_fewer() -> None:
    # Arrange: staff 1 can work either day, staff 2 only Monday, both have a limit of one slot.
    # Giving Monday to staff 1 would leave Tuesday uncovered.
    staff = [_staff(1, weekly_limit=1), _staff(2, weekly_limit=1)]
    availability = {**_available(1, (MON, LUNCH), (TUE, LUNCH)), **_available(2, (MON, LUNCH))}

    # Act
    result = solve_schedule(staff, [_slot(MON), _slot(TUE)], availability)

    # Assert
    assert _placed(result) == {(1, TUE, LUNCH), (2, MON, LUNCH)}
    assert result.shortfalls == []


def test_the_same_input_gives_the_same_schedule_so_regenerating_does_not_shuffle_it() -> None:
    # Arrange
    staff = [_staff(1), _staff(2), _staff(3)]
    slots = [_slot(MON), _slot(TUE), _slot(WED)]
    availability = {
        **_available(1, (MON, LUNCH), (TUE, LUNCH), (WED, LUNCH)),
        **_available(2, (MON, LUNCH), (TUE, LUNCH), (WED, LUNCH)),
        **_available(3, (MON, LUNCH), (TUE, LUNCH), (WED, LUNCH)),
    }

    # Act
    first = solve_schedule(staff, slots, availability)
    second = solve_schedule(staff, slots, availability)

    # Assert
    assert first == second


@pytest.mark.parametrize("preferring", [1, 2])
def test_grants_the_preferred_slot_when_several_staff_members_could_take_it(preferring: int) -> None:
    # Arrange
    availability = {**_available(1, (MON, LUNCH)), **_available(2, (MON, LUNCH))}
    availability[(preferring, MON, LUNCH)] = Availability.preferred

    # Act
    result = solve_schedule([_staff(1), _staff(2)], [_slot(MON)], availability)

    # Assert
    assert _placed(result) == {(preferring, MON, LUNCH)}


def test_covering_the_need_wins_over_granting_a_preference() -> None:
    # Arrange: staff 1 prefers Monday but is also the only one who can cover Tuesday.
    staff = [_staff(1, weekly_limit=1), _staff(2, weekly_limit=1)]
    availability = {**_available(2, (MON, LUNCH)), (1, MON, LUNCH): Availability.preferred}
    availability[(1, TUE, LUNCH)] = Availability.available

    # Act
    result = solve_schedule(staff, [_slot(MON), _slot(TUE)], availability)

    # Assert
    assert _placed(result) == {(1, TUE, LUNCH), (2, MON, LUNCH)}
    assert result.shortfalls == []


def test_spreads_the_weekend_slots_evenly_across_the_staff_members_who_could_take_them() -> None:
    # Arrange: two staff members can work every weekend slot; nobody prefers any.
    weekend = [(FRI, DINNER), (SAT, LUNCH), (SAT, DINNER), (SUN, LUNCH)]
    availability = {**_available(1, *weekend), **_available(2, *weekend)}
    slots = [_slot(weekday, shift_id, is_weekend=True) for weekday, shift_id in weekend]

    # Act
    result = solve_schedule([_staff(1), _staff(2)], slots, availability)

    # Assert
    weekend_slots_per_staff = sorted(sum(1 for a in result.assignments if a.staff_member_id == i) for i in (1, 2))
    assert weekend_slots_per_staff == [2, 2]


def test_the_weekend_spread_never_leaves_a_weekend_slot_uncovered() -> None:
    # Arrange: only staff 1 can work the weekend, so an even spread is impossible.
    weekend = [(SAT, LUNCH), (SUN, LUNCH)]
    availability = _available(1, *weekend)

    # Act
    result = solve_schedule([_staff(1), _staff(2)], [_slot(d, s, is_weekend=True) for d, s in weekend], availability)

    # Assert
    assert _placed(result) == {(1, SAT, LUNCH), (1, SUN, LUNCH)}
    assert result.shortfalls == []


def test_spreads_the_weekend_within_each_station_even_when_another_station_has_fewer_staff() -> None:
    # Arrange: one floor staff member must work every floor weekend slot, which must not excuse an uneven kitchen.
    weekend = [(FRI, DINNER), (SAT, LUNCH), (SUN, LUNCH)]
    kitchen_weekend = [*weekend, (SAT, DINNER)]
    availability = {
        **_available(1, *kitchen_weekend),
        **_available(2, *kitchen_weekend),
        **_available(3, *weekend),
    }
    slots = [_slot(d, s, KITCHEN, is_weekend=True) for d, s in kitchen_weekend]
    slots += [_slot(d, s, FLOOR, is_weekend=True) for d, s in weekend]
    staff = [_staff(1), _staff(2), _staff(3, station=FLOOR)]

    # Act
    result = solve_schedule(staff, slots, availability)

    # Assert
    kitchen_per_member = sorted(sum(1 for a in result.assignments if a.staff_member_id == i) for i in (1, 2))
    assert kitchen_per_member == [2, 2]
