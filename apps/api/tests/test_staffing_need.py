"""GET /staffing-need through the HTTP API: the manager's own restaurant only."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlmodel import Session, col, delete, select

from app.domain.demand import DEMAND_WINDOW_WEEKS, RESERVATION_CLICK_WEIGHT, VisitorEventKind
from app.models import Restaurant, Role, Station, StationCapacity, User, VisitorEvent
from app.seed import SEED, SHIFTS, STATION_CAPACITIES

LUNCH_BAR, BISTRO = SEED[0][0], SEED[1][0]
MANAGER_ONLY_PATHS = ["/staffing-need"]

# 2026-07-06 is a Monday, two days before the tests' `now` (conftest.NOW). Madrid is UTC+2 in July, so 11:15 UTC
# is 13:15 restaurant time: inside lunch (11–16).
MONDAY_1315_MADRID = datetime(2026, 7, 6, 11, 15, tzinfo=UTC)


def _auth(client: TestClient, name: str) -> dict[str, str]:
    users = client.get("/demo/users").json()["data"]
    token = next(u["demo_token"] for u in users if u["name"] == name)
    return {"Authorization": f"Bearer {token}"}


def _manager_of(restaurant_name: str) -> str:
    return next(manager for name, manager, _ in SEED if name == restaurant_name)


def _restaurant_id(session: Session, restaurant_name: str) -> int:
    restaurant_id = session.exec(select(Restaurant.id).where(Restaurant.name == restaurant_name)).one()
    assert restaurant_id is not None
    return restaurant_id


def _set_visitor_events(engine: Engine, restaurant_name: str, events: list[tuple[VisitorEventKind, datetime]]) -> None:
    """Swap every seeded visitor event for hand-built ones in one restaurant."""
    with Session(engine) as session:
        session.exec(delete(VisitorEvent))
        restaurant_id = _restaurant_id(session, restaurant_name)
        session.add_all(VisitorEvent(restaurant_id=restaurant_id, kind=k, occurred_at=t) for k, t in events)
        session.commit()


def _set_capacity(engine: Engine, restaurant_name: str, station: Station, capacity: int, cap: int) -> None:
    with Session(engine) as session:
        row = session.exec(
            select(StationCapacity).where(
                StationCapacity.restaurant_id == _restaurant_id(session, restaurant_name),
                StationCapacity.station == station,
            )
        ).one()
        row.capacity = capacity
        row.staffing_need_cap = cap
        session.commit()


def _every_week_a_reservation_click() -> list[tuple[VisitorEventKind, datetime]]:
    """A click at Monday 13:15 in each week of the window: Monday 13h has a weekly demand of exactly one click."""
    return [
        (VisitorEventKind.reservation_click, MONDAY_1315_MADRID - timedelta(weeks=week))
        for week in range(DEMAND_WINDOW_WEEKS)
    ]


def _need(body: dict, weekday: str, shift_name: str, station: str) -> dict:
    return next(
        n
        for n in body["data"]
        if n["weekday"] == weekday and n["shift"]["name"] == shift_name and n["station"] == station
    )


def test_a_manager_gets_a_need_for_every_weekday_shift_and_station_of_their_restaurant(client: TestClient) -> None:
    # Arrange
    headers = _auth(client, _manager_of(LUNCH_BAR))

    # Act
    response = client.get("/staffing-need", headers=headers)

    # Assert
    assert response.status_code == 200
    body = response.json()
    assert body["count"] == len(body["data"]) == 7 * len(SHIFTS) * len(Station)
    assert all(set(n) == {"weekday", "shift", "station", "demand", "staffing_need"} for n in body["data"])
    assert all(set(n["shift"]) == {"id", "name", "start_hour", "end_hour"} for n in body["data"])
    assert [n["weekday"] for n in body["data"]][:1] == ["monday"]
    assert body["data"][-1]["weekday"] == "sunday"


def test_the_need_is_the_slots_demand_divided_by_the_station_capacity_rounded_up(
    client: TestClient, engine: Engine
) -> None:
    # Arrange
    _set_visitor_events(engine, LUNCH_BAR, _every_week_a_reservation_click())
    _set_capacity(engine, LUNCH_BAR, Station.kitchen, capacity=4, cap=5)
    _set_capacity(engine, LUNCH_BAR, Station.floor, capacity=20, cap=5)
    headers = _auth(client, _manager_of(LUNCH_BAR))

    # Act
    response = client.get("/staffing-need", headers=headers)

    # Assert
    body = response.json()
    kitchen = _need(body, "monday", "lunch", "kitchen")
    floor = _need(body, "monday", "lunch", "floor")
    assert kitchen["demand"] == RESERVATION_CLICK_WEIGHT
    assert kitchen["staffing_need"] == 3  # ceil(10 ÷ 4)
    assert floor["staffing_need"] == 1  # ceil(10 ÷ 20) = 1
    assert _need(body, "monday", "dinner", "kitchen")["demand"] == 0


def test_the_need_never_exceeds_the_stations_cap(client: TestClient, engine: Engine) -> None:
    # Arrange
    _set_visitor_events(engine, LUNCH_BAR, _every_week_a_reservation_click())
    _set_capacity(engine, LUNCH_BAR, Station.kitchen, capacity=1, cap=2)
    headers = _auth(client, _manager_of(LUNCH_BAR))

    # Act
    response = client.get("/staffing-need", headers=headers)

    # Assert
    assert _need(response.json(), "monday", "lunch", "kitchen")["staffing_need"] == 2


def test_a_manager_never_sees_the_demand_or_station_capacity_of_another_restaurant(
    client: TestClient, engine: Engine
) -> None:
    # Arrange: the lunch bar has demand and a tiny capacity; the bistro has neither.
    _set_visitor_events(engine, LUNCH_BAR, _every_week_a_reservation_click())
    _set_capacity(engine, LUNCH_BAR, Station.kitchen, capacity=1, cap=9)
    headers = _auth(client, _manager_of(BISTRO))

    # Act
    response = client.get("/staffing-need", headers=headers)

    # Assert
    kitchen = _need(response.json(), "monday", "lunch", "kitchen")
    assert kitchen["demand"] == 0
    assert kitchen["staffing_need"] == 1


@pytest.mark.parametrize("restaurant_name", [LUNCH_BAR, BISTRO])
def test_the_seeded_station_capacities_make_every_slot_need_between_one_and_the_cap(
    client: TestClient, restaurant_name: str
) -> None:
    # Arrange
    headers = _auth(client, _manager_of(restaurant_name))
    caps = {station.value: cap for station, (_, cap) in STATION_CAPACITIES[restaurant_name].items()}

    # Act
    response = client.get("/staffing-need", headers=headers)

    # Assert
    needs = response.json()["data"]
    assert all(1 <= n["staffing_need"] <= caps[n["station"]] for n in needs)
    assert any(n["staffing_need"] > 1 for n in needs)


@pytest.mark.parametrize("path", MANAGER_ONLY_PATHS)
def test_a_worker_gets_403_forbidden(client: TestClient, engine: Engine, path: str) -> None:
    # Arrange
    with Session(engine) as session:
        worker = session.exec(select(User).where(col(User.role) == Role.worker)).first()
        assert worker is not None
        headers = {"Authorization": f"Bearer {worker.demo_token}"}

    # Act
    response = client.get(path, headers=headers)

    # Assert
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "forbidden"


@pytest.mark.parametrize("path", MANAGER_ONLY_PATHS)
def test_a_request_without_a_valid_token_gets_401_unauthenticated(client: TestClient, path: str) -> None:
    # Act
    response = client.get(path, headers={"Authorization": "Bearer nope"})

    # Assert
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthenticated"


def test_the_restaurant_comes_from_the_token_so_a_restaurant_id_in_the_query_is_ignored(
    client: TestClient, engine: Engine
) -> None:
    # Arrange
    _set_visitor_events(engine, LUNCH_BAR, _every_week_a_reservation_click())
    with Session(engine) as session:
        lunch_bar_id = _restaurant_id(session, LUNCH_BAR)
    headers = _auth(client, _manager_of(BISTRO))

    # Act
    response = client.get("/staffing-need", params={"restaurant_id": lunch_bar_id}, headers=headers)

    # Assert
    assert _need(response.json(), "monday", "lunch", "kitchen")["demand"] == 0


def test_the_stations_come_in_the_same_order_whatever_order_their_capacities_were_stored(
    client: TestClient, engine: Engine
) -> None:
    # Arrange: store the floor's capacity before the kitchen's.
    with Session(engine) as session:
        restaurant_id = _restaurant_id(session, LUNCH_BAR)
        rows = session.exec(select(StationCapacity).where(StationCapacity.restaurant_id == restaurant_id)).all()
        saved = [(r.station, r.capacity, r.staffing_need_cap) for r in rows]
        for row in rows:
            session.delete(row)
        session.commit()
        for station, capacity, cap in sorted(saved, key=lambda s: s[0] != Station.floor):
            session.add(
                StationCapacity(restaurant_id=restaurant_id, station=station, capacity=capacity, staffing_need_cap=cap)
            )
        session.commit()
    headers = _auth(client, _manager_of(LUNCH_BAR))

    # Act
    response = client.get("/staffing-need", headers=headers)

    # Assert
    first_slot = [n["station"] for n in response.json()["data"][:2]]
    assert first_slot == ["kitchen", "floor"]
