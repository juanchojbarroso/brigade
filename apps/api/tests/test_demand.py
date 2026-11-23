"""GET /demand through the HTTP API: the manager's own restaurant only."""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlmodel import Session, delete, select

from app.domain.demand import (
    DEMAND_WINDOW_WEEKS,
    RESERVATION_CLICK_WEIGHT,
    RESTAURANT_TIME_ZONE,
    VISIT_WEIGHT,
    VisitorEventKind,
    demand_window_start,
)
from app.models import Restaurant, VisitorEvent

# 2026-07-06 is a Monday, two days before the tests' `now` (conftest.NOW). Madrid is UTC+2 in July, so 11:15 UTC
# is 13:15 restaurant time.
MONDAY_1315_MADRID = datetime(2026, 7, 6, 11, 15, tzinfo=UTC)


def _every_week(name: str, kind: VisitorEventKind, when: datetime) -> list[tuple[str, VisitorEventKind, datetime]]:
    """The same visitor event in each week of the window, so its weekly demand is exactly its weight."""
    return [(name, kind, when - timedelta(weeks=week)) for week in range(DEMAND_WINDOW_WEEKS)]


def _headers(client: TestClient, name: str) -> dict[str, str]:
    users = client.get("/demo/users").json()["data"]
    token = next(u["demo_token"] for u in users if u["name"] == name)
    return {"Authorization": f"Bearer {token}"}


def _restaurant_id(engine: Engine, name: str) -> int:
    with Session(engine) as session:
        restaurant = session.exec(select(Restaurant).where(Restaurant.name == name)).one()
        assert restaurant.id is not None
        return restaurant.id


def _replace_visitor_events(engine: Engine, events: list[tuple[str, VisitorEventKind, datetime]]) -> None:
    """Swap the seeded visitor events for hand-built ones: (restaurant name, kind, when)."""
    with Session(engine) as session:
        session.exec(delete(VisitorEvent))
        session.commit()
    _add_visitor_events(engine, events)


def _add_visitor_events(engine: Engine, events: list[tuple[str, VisitorEventKind, datetime]]) -> None:
    with Session(engine) as session:
        session.add_all(
            VisitorEvent(restaurant_id=_restaurant_id(engine, name), kind=kind, occurred_at=when)
            for name, kind, when in events
        )
        session.commit()


def _cell(body: dict, weekday: str, hour: int) -> dict:
    row = next(r for r in body["rows"] if r["weekday"] == weekday)
    return next(c for c in row["cells"] if c["hour"] == hour)


def test_manager_gets_demand_for_every_weekday_and_hour_in_week_order(client: TestClient, engine: Engine) -> None:
    # Arrange
    _replace_visitor_events(
        engine, _every_week("Mercado Lunch Bar", VisitorEventKind.reservation_click, MONDAY_1315_MADRID)
    )

    # Act
    response = client.get("/demand", headers=_headers(client, "Ana Ruiz"))

    # Assert
    assert response.status_code == 200
    body = response.json()
    assert body["hours"] == list(range(24))
    assert [r["weekday"] for r in body["rows"]] == [
        "monday",
        "tuesday",
        "wednesday",
        "thursday",
        "friday",
        "saturday",
        "sunday",
    ]
    assert all([c["hour"] for c in r["cells"]] == list(range(24)) for r in body["rows"])
    assert _cell(body, "monday", 13) == {"hour": 13, "demand": RESERVATION_CLICK_WEIGHT, "level": 5}
    assert _cell(body, "monday", 12) == {"hour": 12, "demand": 0, "level": 1}
    assert body["visitor_event_count"] == DEMAND_WINDOW_WEEKS


def test_demand_is_per_week_so_one_week_of_clicks_counts_a_quarter(client: TestClient, engine: Engine) -> None:
    # Arrange
    _replace_visitor_events(
        engine, [("Mercado Lunch Bar", VisitorEventKind.reservation_click, MONDAY_1315_MADRID)] * DEMAND_WINDOW_WEEKS
    )

    # Act
    body = client.get("/demand", headers=_headers(client, "Ana Ruiz")).json()

    # Assert
    assert _cell(body, "monday", 13)["demand"] == RESERVATION_CLICK_WEIGHT


def test_visitor_events_outside_the_window_are_ignored_so_old_history_does_not_inflate_demand(
    client: TestClient, engine: Engine, now: datetime
) -> None:
    # Arrange
    oldest_counted = demand_window_start(now)
    _replace_visitor_events(
        engine,
        [
            ("Mercado Lunch Bar", VisitorEventKind.reservation_click, oldest_counted - timedelta(seconds=1)),
            ("Mercado Lunch Bar", VisitorEventKind.reservation_click, now),
            ("Mercado Lunch Bar", VisitorEventKind.reservation_click, now + timedelta(days=1)),
            ("Mercado Lunch Bar", VisitorEventKind.reservation_click, oldest_counted),
        ],
    )

    # Act
    body = client.get("/demand", headers=_headers(client, "Ana Ruiz")).json()

    # Assert
    assert body["visitor_event_count"] == 1


def _demand_in_hours(body: dict, hours: range) -> int:
    return sum(c["demand"] for r in body["rows"] for c in r["cells"] if c["hour"] in hours)


LUNCH_HOURS = range(12, 16)
DINNER_HOURS = range(20, 24)


@pytest.mark.parametrize(
    ("manager", "busy_hours", "quiet_hours"),
    [("Ana Ruiz", LUNCH_HOURS, DINNER_HOURS), ("Carmen Ortega", DINNER_HOURS, LUNCH_HOURS)],
    ids=["Mercado Lunch Bar is lunch-heavy", "Noche Bistro is dinner-heavy"],
)
def test_seeded_demand_differs_per_restaurant_so_switching_user_visibly_changes_the_heatmap(
    client: TestClient, manager: str, busy_hours: range, quiet_hours: range
) -> None:
    # Arrange
    headers = _headers(client, manager)

    # Act
    body = client.get("/demand", headers=headers).json()

    # Assert
    assert _demand_in_hours(body, busy_hours) > 2 * _demand_in_hours(body, quiet_hours)


def test_seed_fills_each_restaurants_demand_window_with_every_kind_of_visitor_event(
    engine: Engine, now: datetime
) -> None:
    # Act
    with Session(engine) as session:
        events = session.exec(select(VisitorEvent)).all()

    # Assert
    for name in ("Mercado Lunch Bar", "Noche Bistro"):
        restaurant_id = _restaurant_id(engine, name)
        own = [e for e in events if e.restaurant_id == restaurant_id]
        assert all(demand_window_start(now) <= e.occurred_at < now for e in own)
        days = {e.occurred_at.astimezone(RESTAURANT_TIME_ZONE).date() for e in own}
        assert len(days) == DEMAND_WINDOW_WEEKS * 7 + 1  # the window starts and ends part-way through a day
        assert {e.kind for e in own} == set(VisitorEventKind)


def test_adding_another_restaurants_visitor_events_leaves_my_demand_unchanged(
    client: TestClient, engine: Engine
) -> None:
    # Arrange
    headers = _headers(client, "Ana Ruiz")
    before = client.get("/demand", headers=headers).json()
    _add_visitor_events(engine, [("Noche Bistro", VisitorEventKind.reservation_click, MONDAY_1315_MADRID)] * 50)

    # Act
    after = client.get("/demand", headers=headers).json()

    # Assert
    assert after == before


@pytest.mark.parametrize(
    ("manager", "demand", "visitor_event_count"),
    [
        ("Ana Ruiz", VISIT_WEIGHT, DEMAND_WINDOW_WEEKS),
        ("Carmen Ortega", 2 * RESERVATION_CLICK_WEIGHT, 2 * DEMAND_WINDOW_WEEKS),
    ],
)
def test_each_manager_sees_only_their_own_restaurants_visitor_events(
    client: TestClient, engine: Engine, manager: str, demand: int, visitor_event_count: int
) -> None:
    # Arrange
    _replace_visitor_events(
        engine,
        [
            *_every_week("Mercado Lunch Bar", VisitorEventKind.visit, MONDAY_1315_MADRID),
            *_every_week("Noche Bistro", VisitorEventKind.reservation_click, MONDAY_1315_MADRID),
            *_every_week("Noche Bistro", VisitorEventKind.reservation_click, MONDAY_1315_MADRID),
        ],
    )
    headers = _headers(client, manager)

    # Act
    body = client.get("/demand", headers=headers).json()

    # Assert
    assert _cell(body, "monday", 13)["demand"] == demand
    assert body["visitor_event_count"] == visitor_event_count


def test_demand_takes_no_restaurant_from_the_query_so_a_manager_cannot_ask_for_another_one(
    client: TestClient, engine: Engine
) -> None:
    # Arrange
    _replace_visitor_events(engine, [("Noche Bistro", VisitorEventKind.visit, MONDAY_1315_MADRID)])
    noche_id = _restaurant_id(engine, "Noche Bistro")

    # Act
    response = client.get(f"/demand?restaurant_id={noche_id}", headers=_headers(client, "Ana Ruiz"))

    # Assert
    assert response.json()["visitor_event_count"] == 0


def test_with_no_visitor_events_demand_is_all_zero_and_says_so(client: TestClient, engine: Engine) -> None:
    # Arrange
    _replace_visitor_events(engine, [])

    # Act
    body = client.get("/demand", headers=_headers(client, "Ana Ruiz")).json()

    # Assert
    assert body["visitor_event_count"] == 0
    assert all(c["demand"] == 0 and c["level"] == 1 for r in body["rows"] for c in r["cells"])
    assert body["levels"] == [{"level": 1, "min_demand": 0, "max_demand": 0}]


def test_a_worker_gets_403_because_demand_is_a_manager_view(client: TestClient) -> None:
    # Act
    response = client.get("/demand", headers=_headers(client, "Luis Gómez"))

    # Assert
    assert response.status_code == 403
    assert response.json() == {"error": {"code": "forbidden", "message": "Forbidden"}}


def test_demand_without_a_valid_token_is_401(client: TestClient) -> None:
    # Act
    response = client.get("/demand", headers={"Authorization": "Bearer not-a-demo-token"})

    # Assert
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthenticated"


def test_demand_without_a_token_is_401_unauthenticated(client: TestClient) -> None:
    # Act
    response = client.get("/demand")

    # Assert
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthenticated"


def test_with_demo_mode_off_demand_is_401_so_auth_fails_closed(
    client: TestClient, make_client: Callable[..., TestClient]
) -> None:
    # Arrange
    headers = _headers(client, "Ana Ruiz")

    # Act
    response = make_client(is_demo_mode=False).get("/demand", headers=headers)

    # Assert
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthenticated"
