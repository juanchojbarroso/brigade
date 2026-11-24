"""Fake demo data, rebuilt from scratch on every API start in DEMO_MODE; `python -m app.seed` does it by hand."""

import random
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, time, timedelta

from sqlalchemy import Engine, insert
from sqlmodel import Session, SQLModel

from app.domain.availability import Availability
from app.domain.demand import (
    DEMAND_WINDOW_WEEKS,
    RESTAURANT_TIME_ZONE,
    WEEKDAYS,
    VisitorEventKind,
    VisitorEventSignal,
    Weekday,
    demand_window_start,
)
from app.models import (
    Restaurant,
    Role,
    Shift,
    StaffAvailability,
    StaffMember,
    Station,
    StationCapacity,
    User,
    VisitorEvent,
)

DEMO_TOKEN_BYTES = 24

# (restaurant, manager, workers).
SEED = [
    ("Mercado Lunch Bar", "Ana Ruiz", ["Luis Gómez", "Marta Vidal", "Pablo Sanz"]),
    ("Noche Bistro", "Carmen Ortega", ["Diego Romero", "Elena Navarro", "Hugo Molina"]),
]

# Staff members per restaurant: (name, station, weekly limit). Each worker above is linked to the one with their name;
# the rest have no user yet. Managers are not staff members.
TEAMS: dict[str, list[tuple[str, Station, int]]] = {
    "Mercado Lunch Bar": [
        ("Luis Gómez", Station.kitchen, 5),
        ("Marta Vidal", Station.floor, 4),
        ("Pablo Sanz", Station.floor, 5),
        ("Sofía Castro", Station.kitchen, 3),
        ("Raúl Iglesias", Station.kitchen, 5),
        ("Lucía Serrano", Station.floor, 2),
    ],
    "Noche Bistro": [
        ("Diego Romero", Station.kitchen, 5),
        ("Elena Navarro", Station.floor, 5),
        ("Hugo Molina", Station.kitchen, 4),
        ("Irene Prieto", Station.floor, 3),
        ("Javier Cano", Station.floor, 5),
        ("Nuria Vega", Station.kitchen, 2),
    ],
}

# (name, start hour, end hour): the same two shifts for every restaurant.
SHIFTS = [("lunch", 11, 16), ("dinner", 17, 23)]

# Per restaurant and station: (station capacity, cap on the staffing need). Capacity is demand per week that one staff
# member handles; sized so the heatmap's busy slots need several staff members and quiet ones need one.
STATION_CAPACITIES: dict[str, dict[Station, tuple[int, int]]] = {
    "Mercado Lunch Bar": {Station.kitchen: (70, 4), Station.floor: (90, 4)},
    "Noche Bistro": {Station.kitchen: (80, 4), Station.floor: (100, 4)},
}

# Availability is seeded for every staff member and slot (workers edit their own later). A fixed random seed, separate
# from the visitor events, so every demo shows the same schedule and the heatmap does not move.
AVAILABILITY_RANDOM_SEED = 11
AVAILABILITY_SHARES: dict[Availability, float] = {
    Availability.preferred: 0.25,
    Availability.available: 0.50,
    Availability.unavailable: 0.25,
}

# Simulated visitor events fill the demand window; a fixed random seed so every demo shows the same heatmap.
VISITOR_EVENT_RANDOM_SEED = 9
# Each hour's count varies by up to ±25% around the pattern, so the weeks are not identical.
VISITOR_EVENT_JITTER = 0.25
# Share of visitor events of each kind. Most people just visit; few click to reserve.
VISITOR_EVENT_KIND_SHARES: dict[VisitorEventKind, float] = {
    VisitorEventKind.visit: 0.70,
    VisitorEventKind.menu_view: 0.22,
    VisitorEventKind.reservation_click: 0.08,
}


@dataclass(frozen=True)
class DemandPattern:
    """Visitor events per hour (restaurant time) on an ordinary day, scaled per weekday."""

    visitor_events_per_hour: dict[int, int]
    weekday_factor: dict[Weekday, float]


DEMAND_PATTERNS: dict[str, DemandPattern] = {
    # Lunch-heavy: office crowd on weekdays, peak 13–14h, quiet evenings and weekends.
    "Mercado Lunch Bar": DemandPattern(
        visitor_events_per_hour={
            9: 3,
            10: 5,
            11: 10,
            12: 22,
            13: 30,
            14: 28,
            15: 14,
            16: 5,
            17: 3,
            18: 3,
            19: 4,
            20: 5,
            21: 4,
            22: 2,
        },
        weekday_factor={
            Weekday.monday: 1.0,
            Weekday.tuesday: 1.0,
            Weekday.wednesday: 1.0,
            Weekday.thursday: 1.0,
            Weekday.friday: 1.0,
            Weekday.saturday: 0.7,
            Weekday.sunday: 0.4,
        },
    ),
    # Dinner-heavy: peak 21h, busiest Friday and Saturday.
    "Noche Bistro": DemandPattern(
        visitor_events_per_hour={
            11: 2,
            12: 3,
            13: 5,
            14: 5,
            15: 3,
            16: 2,
            17: 4,
            18: 8,
            19: 14,
            20: 24,
            21: 30,
            22: 26,
            23: 12,
        },
        weekday_factor={
            Weekday.monday: 0.6,
            Weekday.tuesday: 0.6,
            Weekday.wednesday: 0.8,
            Weekday.thursday: 1.0,
            Weekday.friday: 1.4,
            Weekday.saturday: 1.6,
            Weekday.sunday: 0.9,
        },
    ),
}


def simulate_visitor_events(pattern: DemandPattern, now: datetime, rng: random.Random) -> list[VisitorEventSignal]:
    """Visitor events following the pattern for exactly the demand window before `now`, so every weekday and hour
    falls in it `DEMAND_WINDOW_WEEKS` times."""
    kinds = list(VISITOR_EVENT_KIND_SHARES)
    shares = list(VISITOR_EVENT_KIND_SHARES.values())
    start = demand_window_start(now)
    first_day = start.astimezone(RESTAURANT_TIME_ZONE).date()
    events = []
    # One extra day: the window starts and ends part-way through a day; events outside it are dropped below.
    for offset in range(DEMAND_WINDOW_WEEKS * 7 + 1):
        day = first_day + timedelta(days=offset)
        factor = pattern.weekday_factor[WEEKDAYS[day.weekday()]]
        for hour, per_hour in pattern.visitor_events_per_hour.items():
            jitter = rng.uniform(1 - VISITOR_EVENT_JITTER, 1 + VISITOR_EVENT_JITTER)
            for _ in range(round(per_hour * factor * jitter)):
                local = datetime.combine(day, time(hour, rng.randrange(60)), tzinfo=RESTAURANT_TIME_ZONE)
                occurred_at = local.astimezone(UTC)
                if start <= occurred_at < now:
                    events.append(VisitorEventSignal(kind=rng.choices(kinds, shares)[0], occurred_at=occurred_at))
    return events


def seed(engine: Engine, now: datetime | None = None) -> None:
    """Drop every table, recreate it and insert the demo data, with visitor events in the demand window before `now`.

    Fresh demo tokens on each run. shortcut: the events do not move with time, so a long-running API slowly loses
    them from the window; restart it (it reseeds) or reseed with `python -m app.seed`.
    """
    SQLModel.metadata.drop_all(engine)
    SQLModel.metadata.create_all(engine)
    rng = random.Random(VISITOR_EVENT_RANDOM_SEED)
    availability_rng = random.Random(AVAILABILITY_RANDOM_SEED)
    now = now or datetime.now(UTC)
    with Session(engine) as session:
        for restaurant_name, manager, workers in SEED:
            restaurant = Restaurant(name=restaurant_name)
            session.add(restaurant)
            session.flush()  # assigns restaurant.id
            shifts = [
                Shift(name=name, start_hour=start, end_hour=end, restaurant_id=restaurant.id)
                for name, start, end in SHIFTS
            ]
            session.add_all(shifts)
            session.add_all(
                StationCapacity(restaurant_id=restaurant.id, station=station, capacity=capacity, staffing_need_cap=cap)
                for station, (capacity, cap) in STATION_CAPACITIES[restaurant_name].items()
            )
            staff = {
                name: StaffMember(name=name, station=station, weekly_limit=limit, restaurant_id=restaurant.id)
                for name, station, limit in TEAMS[restaurant_name]
            }
            session.add_all(staff.values())
            session.flush()  # assigns staff member ids (and shift ids)
            statuses = list(AVAILABILITY_SHARES)
            shares = list(AVAILABILITY_SHARES.values())
            session.add_all(
                StaffAvailability(
                    restaurant_id=restaurant.id,
                    staff_member_id=staff_member.id,
                    weekday=weekday,
                    shift_id=shift.id,
                    status=availability_rng.choices(statuses, shares)[0],
                )
                for staff_member in staff.values()
                for weekday in Weekday
                for shift in shifts
            )
            people = [(manager, Role.manager, None)] + [(w, Role.worker, staff[w].id) for w in workers]
            session.add_all(
                User(
                    name=name,
                    role=role,
                    restaurant_id=restaurant.id,
                    staff_member_id=staff_member_id,
                    demo_token=secrets.token_urlsafe(DEMO_TOKEN_BYTES),
                )
                for name, role, staff_member_id in people
            )
            events = simulate_visitor_events(DEMAND_PATTERNS[restaurant_name], now, rng)
            # Bulk insert: thousands of rows, and the test suite seeds a fresh database per test.
            session.execute(
                insert(VisitorEvent),
                [{"restaurant_id": restaurant.id, "kind": e.kind, "occurred_at": e.occurred_at} for e in events],
            )
        session.commit()


if __name__ == "__main__":
    from app.config import get_settings
    from app.db import make_engine

    seed(make_engine(get_settings().database_url))
