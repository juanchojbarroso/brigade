"""Demand: the weighted sum of visitor events per weekday and hour of a typical week. Pure: no DB, no FastAPI, no clock.

Callers pass only one restaurant's visitor events from the demand window: tenancy and the window are filtered
before this runs, and "now" is passed in.
"""

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum
from typing import Literal
from zoneinfo import ZoneInfo

# Demand points one visitor event adds to its weekday and hour. A reservation click is the
# strongest sign someone is coming, a menu view a weaker one, a plain visit the weakest.
VISIT_WEIGHT = 1
MENU_VIEW_WEIGHT = 3
RESERVATION_CLICK_WEIGHT = 10

# Demand is per week: the visitor events of the last DEMAND_WINDOW_WEEKS weeks, divided by that number of weeks.
DEMAND_WINDOW_WEEKS = 4

# Weekday and hour are the restaurant's wall-clock time. shortcut: both demo restaurants are in Madrid;
# a per-restaurant time zone arrives when a restaurant elsewhere does.
RESTAURANT_TIME_ZONE = ZoneInfo("Europe/Madrid")

# Steps of the heatmap's greyscale ramp (DESIGN.md: chart-1…5), lightest first.
DemandLevel = Literal[1, 2, 3, 4, 5]
DEMAND_LEVELS: tuple[DemandLevel, ...] = (1, 2, 3, 4, 5)

HOURS_PER_DAY = 24


class VisitorEventKind(StrEnum):
    visit = "visit"
    menu_view = "menu_view"
    reservation_click = "reservation_click"


class Weekday(StrEnum):
    """In week order, Monday first (`datetime.weekday()` order)."""

    monday = "monday"
    tuesday = "tuesday"
    wednesday = "wednesday"
    thursday = "thursday"
    friday = "friday"
    saturday = "saturday"
    sunday = "sunday"


WEIGHTS: dict[VisitorEventKind, int] = {
    VisitorEventKind.visit: VISIT_WEIGHT,
    VisitorEventKind.menu_view: MENU_VIEW_WEIGHT,
    VisitorEventKind.reservation_click: RESERVATION_CLICK_WEIGHT,
}
WEEKDAYS = list(Weekday)


@dataclass(frozen=True)
class VisitorEventSignal:
    """What demand needs from a visitor event. `occurred_at` is timezone-aware."""

    kind: VisitorEventKind
    occurred_at: datetime


def demand_window_start(now: datetime) -> datetime:
    """The oldest moment that counts: visitor events in [this, now) make up demand."""
    return now - timedelta(weeks=DEMAND_WINDOW_WEEKS)


def demand_by_weekday_and_hour(events: Iterable[VisitorEventSignal]) -> dict[tuple[Weekday, int], int]:
    """Weighted sum per (weekday, hour) in restaurant time, per week of the window.

    Rounded half up to a whole number, so the heatmap shows integers and levels stay integer arithmetic.
    Weekday/hour pairs with no events are left out.
    """
    total: Counter[tuple[Weekday, int]] = Counter()
    for event in events:
        local = event.occurred_at.astimezone(RESTAURANT_TIME_ZONE)
        total[(WEEKDAYS[local.weekday()], local.hour)] += WEIGHTS[event.kind]
    return {key: (2 * value + DEMAND_WINDOW_WEEKS) // (2 * DEMAND_WINDOW_WEEKS) for key, value in total.items()}


@dataclass(frozen=True)
class DemandLevelRange:
    """The whole-number demand values one heatmap level covers, both ends included."""

    level: DemandLevel
    min_demand: int
    max_demand: int


def demand_level(demand: int, busiest_hour_demand: int) -> DemandLevel:
    """Heatmap level 1–5: zero to the busiest hour split into equal steps. Zero is always level 1."""
    if demand <= 0 or busiest_hour_demand <= 0:
        return DEMAND_LEVELS[0]
    step = -(-demand * len(DEMAND_LEVELS) // busiest_hour_demand)  # ceil without floats
    return DEMAND_LEVELS[min(step, len(DEMAND_LEVELS)) - 1]


def demand_level_ranges(busiest_hour_demand: int) -> list[DemandLevelRange]:
    """The legend: each level with the demand values it covers. Levels no whole number falls in are left out."""
    steps = len(DEMAND_LEVELS)
    ranges = []
    for level in DEMAND_LEVELS:
        low = 0 if level == 1 else (level - 1) * busiest_hour_demand // steps + 1
        high = level * busiest_hour_demand // steps
        if low <= high:
            ranges.append(DemandLevelRange(level=level, min_demand=low, max_demand=high))
    return ranges


@dataclass(frozen=True)
class DemandCell:
    hour: int
    demand: int
    level: DemandLevel


@dataclass(frozen=True)
class DemandRow:
    weekday: Weekday
    cells: list[DemandCell]


@dataclass(frozen=True)
class DemandHeatmap:
    """Every weekday (Monday first) × every hour, zeros included, with each cell's level and the legend."""

    hours: list[int]
    rows: list[DemandRow]
    levels: list[DemandLevelRange]
    visitor_event_count: int


def demand_heatmap(events: list[VisitorEventSignal]) -> DemandHeatmap:
    demand = demand_by_weekday_and_hour(events)
    busiest_hour_demand = max(demand.values(), default=0)
    hours = list(range(HOURS_PER_DAY))
    rows = []
    for weekday in Weekday:
        cells = []
        for hour in hours:
            value = demand.get((weekday, hour), 0)
            cells.append(DemandCell(hour=hour, demand=value, level=demand_level(value, busiest_hour_demand)))
        rows.append(DemandRow(weekday=weekday, cells=cells))
    return DemandHeatmap(
        hours=hours,
        rows=rows,
        levels=demand_level_ranges(busiest_hour_demand),
        visitor_event_count=len(events),
    )
