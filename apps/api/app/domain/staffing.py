"""Staffing need: how many staff members a station needs in a slot. Pure: no DB, no FastAPI, no clock.

Callers pass one restaurant's demand, shifts and station rules: tenancy is filtered before this runs.
"""

from collections.abc import Mapping
from dataclasses import dataclass

from app.domain.demand import Weekday

# Even a quiet slot needs someone at the station.
MIN_STAFFING_NEED = 1


def staffing_need(demand: int, capacity: int, cap: int) -> int:
    """ceil(demand ÷ capacity), at least `MIN_STAFFING_NEED`, at most `cap`.

    `capacity` is the demand one staff member at the station can handle. `capacity` and `cap` must be positive.
    """
    if capacity < 1 or cap < 1:
        raise ValueError(f"capacity and cap must be positive, got capacity={capacity} and cap={cap}")
    needed = -(-demand // capacity)  # ceil without floats
    return min(max(needed, MIN_STAFFING_NEED), cap)


@dataclass(frozen=True)
class ShiftHours:
    """A shift's hours in restaurant time: it covers `start_hour` up to, not including, `end_hour`."""

    id: int
    name: str
    start_hour: int
    end_hour: int


@dataclass(frozen=True)
class StationRule:
    """What one restaurant sets for one station: the station capacity and the cap on the staffing need."""

    station: str
    capacity: int
    cap: int


@dataclass(frozen=True)
class SlotStaffingNeed:
    """The staffing need of one station in one slot (a shift on a weekday), with the demand it came from."""

    weekday: Weekday
    shift: ShiftHours
    station: str
    demand: int
    staffing_need: int


def staffing_needs(
    demand: Mapping[tuple[Weekday, int], int], shifts: list[ShiftHours], rules: list[StationRule]
) -> list[SlotStaffingNeed]:
    """The staffing need of every slot and station: weekday order, then shifts by start hour, then the given stations.

    A slot's demand is the demand of the hours the shift covers. Weekday/hour pairs missing from `demand` count as zero.
    """
    needs = []
    for weekday in Weekday:
        for shift in sorted(shifts, key=lambda s: s.start_hour):
            slot_demand = sum(demand.get((weekday, hour), 0) for hour in range(shift.start_hour, shift.end_hour))
            for rule in rules:
                need = staffing_need(slot_demand, rule.capacity, rule.cap)
                needs.append(
                    SlotStaffingNeed(
                        weekday=weekday, shift=shift, station=rule.station, demand=slot_demand, staffing_need=need
                    )
                )
    return needs
