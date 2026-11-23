"""Demand as a pure calculation: small hand-built visitor events, no database."""

from datetime import UTC, datetime, timedelta

import pytest

from app.domain.demand import (
    DEMAND_WINDOW_WEEKS,
    MENU_VIEW_WEIGHT,
    RESERVATION_CLICK_WEIGHT,
    VISIT_WEIGHT,
    DemandLevelRange,
    VisitorEventKind,
    VisitorEventSignal,
    Weekday,
    demand_by_weekday_and_hour,
    demand_level,
    demand_level_ranges,
    demand_window_start,
)

# 2026-07-06 is a Monday. Madrid is UTC+2 in July, so 10:15 UTC is 12:15 local.
MONDAY_NOON_UTC = datetime(2026, 7, 6, 10, 15, tzinfo=UTC)


def _once_a_week(kind: VisitorEventKind, occurred_at: datetime) -> list[VisitorEventSignal]:
    """The same visitor event in every week of the window, so its weekly demand is exactly its weight."""
    return [
        VisitorEventSignal(kind=kind, occurred_at=occurred_at - timedelta(weeks=week))
        for week in range(DEMAND_WINDOW_WEEKS)
    ]


def test_weights_rank_reservation_click_over_menu_view_over_visit() -> None:
    # Assert
    assert RESERVATION_CLICK_WEIGHT > MENU_VIEW_WEIGHT > VISIT_WEIGHT > 0


def test_demand_is_the_weighted_sum_of_the_events_in_the_same_weekday_and_hour() -> None:
    # Arrange
    events = [
        *_once_a_week(VisitorEventKind.visit, MONDAY_NOON_UTC),
        *_once_a_week(VisitorEventKind.menu_view, MONDAY_NOON_UTC.replace(minute=59)),
        *_once_a_week(VisitorEventKind.reservation_click, MONDAY_NOON_UTC.replace(minute=0)),
    ]

    # Act
    demand = demand_by_weekday_and_hour(events)

    # Assert
    assert demand == {(Weekday.monday, 12): VISIT_WEIGHT + MENU_VIEW_WEIGHT + RESERVATION_CLICK_WEIGHT}


def test_weekday_and_hour_are_restaurant_time_so_a_late_utc_sunday_event_counts_on_monday_morning() -> None:
    # Arrange
    sunday_late_utc = datetime(2026, 7, 5, 23, 30, tzinfo=UTC)  # Monday 01:30 in Madrid
    events = _once_a_week(VisitorEventKind.visit, sunday_late_utc)

    # Act
    demand = demand_by_weekday_and_hour(events)

    # Assert
    assert demand == {(Weekday.monday, 1): VISIT_WEIGHT}


def test_events_in_different_hours_or_weekdays_are_kept_apart() -> None:
    # Arrange
    events = [
        *_once_a_week(VisitorEventKind.visit, MONDAY_NOON_UTC),
        *_once_a_week(VisitorEventKind.visit, MONDAY_NOON_UTC.replace(hour=11)),
        *_once_a_week(VisitorEventKind.visit, MONDAY_NOON_UTC.replace(day=7)),
    ]

    # Act
    demand = demand_by_weekday_and_hour(events)

    # Assert
    assert demand == {
        (Weekday.monday, 12): VISIT_WEIGHT,
        (Weekday.monday, 13): VISIT_WEIGHT,
        (Weekday.tuesday, 12): VISIT_WEIGHT,
    }


def test_demand_is_per_week_so_the_window_total_is_divided_by_its_number_of_weeks() -> None:
    # Arrange
    one_week_of_clicks = DEMAND_WINDOW_WEEKS  # this many clicks in one week, nothing in the others
    events = [
        VisitorEventSignal(kind=VisitorEventKind.reservation_click, occurred_at=MONDAY_NOON_UTC)
    ] * one_week_of_clicks

    # Act
    demand = demand_by_weekday_and_hour(events)

    # Assert
    assert demand == {(Weekday.monday, 12): RESERVATION_CLICK_WEIGHT}


@pytest.mark.parametrize(
    ("visits_in_the_window", "weekly_demand"),
    [(1, 0), (2, 1), (3, 1), (5, 1), (6, 2)],
    ids=["a quarter rounds down", "a half rounds up", "three quarters round up", "1.25 rounds down", "1.5 rounds up"],
)
def test_weekly_demand_is_rounded_half_up_to_a_whole_number(visits_in_the_window: int, weekly_demand: int) -> None:
    # Arrange
    events = [VisitorEventSignal(kind=VisitorEventKind.visit, occurred_at=MONDAY_NOON_UTC)] * visits_in_the_window

    # Act
    demand = demand_by_weekday_and_hour(events)

    # Assert
    assert demand == {(Weekday.monday, 12): weekly_demand}


def test_the_demand_window_is_the_last_four_weeks_before_now() -> None:
    # Act
    start = demand_window_start(MONDAY_NOON_UTC)

    # Assert
    assert MONDAY_NOON_UTC - start == timedelta(days=28)


@pytest.mark.parametrize(
    ("demand", "busiest_hour_demand", "level"),
    [
        (0, 100, 1),
        (20, 100, 1),
        (21, 100, 2),
        (40, 100, 2),
        (41, 100, 3),
        (80, 100, 4),
        (81, 100, 5),
        (100, 100, 5),
        (1, 2, 3),
        (2, 2, 5),
        (0, 0, 1),
    ],
)
def test_level_splits_zero_to_the_busiest_hour_into_five_equal_steps(
    demand: int, busiest_hour_demand: int, level: int
) -> None:
    # Act
    result = demand_level(demand, busiest_hour_demand=busiest_hour_demand)

    # Assert
    assert result == level


def test_level_ranges_cover_zero_to_the_busiest_hour_for_the_legend() -> None:
    # Act
    ranges = demand_level_ranges(busiest_hour_demand=100)

    # Assert
    assert ranges == [
        DemandLevelRange(level=1, min_demand=0, max_demand=20),
        DemandLevelRange(level=2, min_demand=21, max_demand=40),
        DemandLevelRange(level=3, min_demand=41, max_demand=60),
        DemandLevelRange(level=4, min_demand=61, max_demand=80),
        DemandLevelRange(level=5, min_demand=81, max_demand=100),
    ]


def test_level_ranges_leave_out_steps_no_whole_number_fits_so_the_legend_never_shows_an_empty_range() -> None:
    # Act
    ranges = demand_level_ranges(busiest_hour_demand=2)

    # Assert
    assert ranges == [
        DemandLevelRange(level=1, min_demand=0, max_demand=0),
        DemandLevelRange(level=3, min_demand=1, max_demand=1),
        DemandLevelRange(level=5, min_demand=2, max_demand=2),
    ]


def test_with_no_demand_at_all_the_legend_has_only_the_lowest_level() -> None:
    # Act
    ranges = demand_level_ranges(busiest_hour_demand=0)

    # Assert
    assert ranges == [DemandLevelRange(level=1, min_demand=0, max_demand=0)]
