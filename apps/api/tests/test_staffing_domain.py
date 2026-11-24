"""Staffing need as a pure calculation: plain numbers, no database."""

import pytest

from app.domain.demand import Weekday
from app.domain.staffing import ShiftHours, StationRule, staffing_need, staffing_needs


@pytest.mark.parametrize("demand", [0, 1])
def test_a_quiet_slot_still_needs_one_staff_member_so_the_station_is_never_empty(demand: int) -> None:
    # Act
    need = staffing_need(demand=demand, capacity=10, cap=4)

    # Assert
    assert need == 1


@pytest.mark.parametrize(("demand", "expected"), [(10, 1), (11, 2), (20, 2), (21, 3)])
def test_the_need_rounds_up_so_a_partly_used_staff_member_still_counts(demand: int, expected: int) -> None:
    # Act
    need = staffing_need(demand=demand, capacity=10, cap=9)

    # Assert
    assert need == expected


def test_a_demand_spike_is_capped_so_the_need_never_exceeds_the_cap() -> None:
    # Act
    need = staffing_need(demand=1000, capacity=10, cap=4)

    # Assert
    assert need == 4


LUNCH = ShiftHours(id=1, name="lunch", start_hour=11, end_hour=16)
DINNER = ShiftHours(id=2, name="dinner", start_hour=17, end_hour=23)
KITCHEN = StationRule(station="kitchen", capacity=10, cap=5)
FLOOR = StationRule(station="floor", capacity=20, cap=5)


def test_a_slot_adds_the_demand_of_the_shifts_hours_and_not_the_hour_it_ends_at() -> None:
    # Arrange
    demand = {
        (Weekday.monday, 10): 100,  # before the shift
        (Weekday.monday, 11): 4,  # first hour of the shift
        (Weekday.monday, 15): 5,  # last hour of the shift
        (Weekday.monday, 16): 100,  # the shift ends at 16, so this hour is outside it
        (Weekday.tuesday, 12): 100,  # another weekday
    }

    # Act
    needs = staffing_needs(demand, shifts=[LUNCH], rules=[KITCHEN])

    # Assert
    monday = next(n for n in needs if n.weekday == Weekday.monday)
    assert monday.demand == 9
    assert monday.staffing_need == 1


def test_every_slot_and_station_gets_a_need_in_week_order_even_with_no_demand() -> None:
    # Act
    needs = staffing_needs({}, shifts=[DINNER, LUNCH], rules=[KITCHEN, FLOOR])

    # Assert
    assert len(needs) == 7 * 2 * 2
    assert [(n.weekday, n.shift.name, n.station) for n in needs[:4]] == [
        (Weekday.monday, "lunch", "kitchen"),
        (Weekday.monday, "lunch", "floor"),
        (Weekday.monday, "dinner", "kitchen"),
        (Weekday.monday, "dinner", "floor"),
    ]
    assert needs[-1].weekday == Weekday.sunday
    assert {n.staffing_need for n in needs} == {1}


def test_each_station_uses_its_own_capacity_and_cap() -> None:
    # Arrange
    demand = {(Weekday.friday, 12): 60}

    # Act
    needs = staffing_needs(demand, shifts=[LUNCH], rules=[KITCHEN, FLOOR])

    # Assert
    friday = {n.station: n.staffing_need for n in needs if n.weekday == Weekday.friday}
    assert friday == {"kitchen": 5, "floor": 3}  # 60 ÷ 10 = 6, capped at 5; 60 ÷ 20 = 3


@pytest.mark.parametrize(("capacity", "cap"), [(0, 4), (-5, 4), (10, 0)])
def test_a_station_rule_that_cannot_divide_or_cap_is_rejected_instead_of_crashing_later(
    capacity: int, cap: int
) -> None:
    # Act / Assert
    with pytest.raises(ValueError, match="positive"):
        staffing_need(demand=10, capacity=capacity, cap=cap)
