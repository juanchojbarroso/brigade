"""GET and PUT /me/availability through the HTTP API: a worker edits only their own availability."""

from datetime import date

import pytest
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy import Engine
from sqlmodel import Session, select

from app.domain.availability import Availability
from app.domain.demand import Weekday
from app.models import Restaurant, Shift, StaffAvailability, User
from app.seed import SEED

LUNCH_BAR, BISTRO = SEED[0][0], SEED[1][0]
WEEK = date(2026, 7, 6)  # a Monday
WEEKDAYS = [d.value for d in Weekday]


def _auth(client: TestClient, name: str) -> dict[str, str]:
    users = client.get("/demo/users").json()["data"]
    token = next(u["demo_token"] for u in users if u["name"] == name)
    return {"Authorization": f"Bearer {token}"}


def _manager_of(restaurant_name: str) -> str:
    return next(manager for name, manager, _ in SEED if name == restaurant_name)


def _workers_of(engine: Engine, restaurant_name: str) -> list[User]:
    with Session(engine) as session:
        restaurant_id = session.exec(select(Restaurant.id).where(Restaurant.name == restaurant_name)).one()
        workers = session.exec(
            select(User).where(User.restaurant_id == restaurant_id, User.staff_member_id != None)  # noqa: E711
        ).all()
        return sorted(workers, key=lambda u: u.id or 0)


def _shift_ids(engine: Engine, restaurant_name: str) -> list[int]:
    with Session(engine) as session:
        restaurant_id = session.exec(select(Restaurant.id).where(Restaurant.name == restaurant_name)).one()
        return sorted(s.id for s in session.exec(select(Shift).where(Shift.restaurant_id == restaurant_id)) if s.id)


def _get(client: TestClient, headers: dict[str, str]) -> Response:
    return client.get("/me/availability", headers=headers)


def _put(client: TestClient, headers: dict[str, str], slots: list[dict]) -> Response:
    return client.put("/me/availability", json={"slots": slots}, headers=headers)


def _statuses(body: dict) -> dict[tuple[str, int], str]:
    return {(s["weekday"], s["shift_id"]): s["status"] for s in body["slots"]}


def _stored_for(engine: Engine, staff_member_id: int) -> dict[tuple[str, int], Availability]:
    with Session(engine) as session:
        rows = session.exec(select(StaffAvailability).where(StaffAvailability.staff_member_id == staff_member_id))
        return {(r.weekday.value, r.shift_id): r.status for r in rows}


def test_a_worker_gets_every_slot_of_the_week_with_their_own_status(client: TestClient, engine: Engine) -> None:
    # Arrange
    worker = _workers_of(engine, LUNCH_BAR)[0]
    shifts = _shift_ids(engine, LUNCH_BAR)
    stored = _stored_for(engine, worker.staff_member_id or 0)

    # Act
    response = _get(client, _auth(client, worker.name))

    # Assert
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"shifts", "slots"}
    assert {s["id"] for s in body["shifts"]} == set(shifts)
    assert len(body["slots"]) == 7 * len(shifts)
    assert _statuses(body) == {key: stored[key].value for key in _statuses(body)}


def test_a_slot_with_no_stored_answer_is_unavailable(client: TestClient, engine: Engine) -> None:
    # Arrange: the worker has answered nothing.
    worker = _workers_of(engine, LUNCH_BAR)[0]
    with Session(engine) as session:
        for row in session.exec(
            select(StaffAvailability).where(StaffAvailability.staff_member_id == worker.staff_member_id)
        ):
            session.delete(row)
        session.commit()

    # Act
    body = _get(client, _auth(client, worker.name)).json()

    # Assert
    assert set(_statuses(body).values()) == {"unavailable"}


def test_putting_availability_replaces_the_whole_week_and_blank_slots_become_unavailable(
    client: TestClient, engine: Engine
) -> None:
    # Arrange
    worker = _workers_of(engine, LUNCH_BAR)[0]
    lunch, dinner = _shift_ids(engine, LUNCH_BAR)[:2]
    headers = _auth(client, worker.name)
    slots = [
        {"weekday": "monday", "shift_id": lunch, "status": "preferred"},
        {"weekday": "friday", "shift_id": dinner, "status": "available"},
    ]

    # Act
    response = _put(client, headers, slots)

    # Assert
    assert response.status_code == 200
    statuses = _statuses(response.json())
    assert statuses[("monday", lunch)] == "preferred"
    assert statuses[("friday", dinner)] == "available"
    assert sorted(s for s in statuses.values() if s != "unavailable") == ["available", "preferred"]
    assert _statuses(_get(client, headers).json()) == statuses


def test_a_worker_only_changes_their_own_availability(client: TestClient, engine: Engine) -> None:
    # Arrange: a colleague at the same restaurant and a worker at the other one.
    worker, colleague = _workers_of(engine, LUNCH_BAR)[:2]
    stranger = _workers_of(engine, BISTRO)[0]
    colleague_before = _stored_for(engine, colleague.staff_member_id or 0)
    stranger_before = _stored_for(engine, stranger.staff_member_id or 0)

    # Act
    _put(client, _auth(client, worker.name), [])

    # Assert
    assert _stored_for(engine, colleague.staff_member_id or 0) == colleague_before
    assert _stored_for(engine, stranger.staff_member_id or 0) == stranger_before


@pytest.mark.parametrize("method", ["get", "put"])
def test_a_manager_gets_403_forbidden(client: TestClient, method: str) -> None:
    # Arrange
    headers = _auth(client, _manager_of(LUNCH_BAR))

    # Act
    response = _get(client, headers) if method == "get" else _put(client, headers, [])

    # Assert
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "forbidden"


@pytest.mark.parametrize("method", ["get", "put"])
def test_a_request_without_a_valid_token_gets_401_unauthenticated(client: TestClient, method: str) -> None:
    # Arrange
    headers = {"Authorization": "Bearer nope"}

    # Act
    response = _get(client, headers) if method == "get" else _put(client, headers, [])

    # Assert
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthenticated"


@pytest.mark.parametrize("extra", ["restaurant_id", "staff_member_id"])
def test_an_id_in_the_body_is_rejected_because_the_caller_comes_from_the_token(
    client: TestClient, engine: Engine, extra: str
) -> None:
    # Arrange
    worker = _workers_of(engine, LUNCH_BAR)[0]

    # Act
    response = client.put("/me/availability", json={"slots": [], extra: 1}, headers=_auth(client, worker.name))

    # Assert
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_an_extra_field_inside_a_slot_is_rejected(client: TestClient, engine: Engine) -> None:
    # Arrange
    worker = _workers_of(engine, LUNCH_BAR)[0]
    lunch = _shift_ids(engine, LUNCH_BAR)[0]
    slot = {"weekday": "monday", "shift_id": lunch, "status": "available", "staff_member_id": 1}

    # Act
    response = _put(client, _auth(client, worker.name), [slot])

    # Assert
    assert response.status_code == 422


def test_a_shift_of_another_restaurant_is_rejected_and_nothing_is_changed(client: TestClient, engine: Engine) -> None:
    # Arrange
    worker = _workers_of(engine, LUNCH_BAR)[0]
    foreign_shift = _shift_ids(engine, BISTRO)[0]
    before = _stored_for(engine, worker.staff_member_id or 0)

    # Act
    response = _put(
        client, _auth(client, worker.name), [{"weekday": "monday", "shift_id": foreign_shift, "status": "available"}]
    )

    # Assert
    assert response.status_code == 422
    assert _stored_for(engine, worker.staff_member_id or 0) == before


def test_the_same_slot_twice_is_rejected(client: TestClient, engine: Engine) -> None:
    # Arrange
    worker = _workers_of(engine, LUNCH_BAR)[0]
    lunch = _shift_ids(engine, LUNCH_BAR)[0]
    slot = {"weekday": "monday", "shift_id": lunch, "status": "available"}

    # Act
    response = _put(client, _auth(client, worker.name), [slot, {**slot, "status": "preferred"}])

    # Assert
    assert response.status_code == 422


def test_an_unknown_status_is_rejected(client: TestClient, engine: Engine) -> None:
    # Arrange
    worker = _workers_of(engine, LUNCH_BAR)[0]
    lunch = _shift_ids(engine, LUNCH_BAR)[0]

    # Act
    response = _put(client, _auth(client, worker.name), [{"weekday": "monday", "shift_id": lunch, "status": "maybe"}])

    # Assert
    assert response.status_code == 422


def _generate(client: TestClient, manager: str) -> Response:
    return client.post("/schedules", json={"week_start": WEEK.isoformat()}, headers=_auth(client, manager))


def test_after_the_worker_edits_and_the_manager_regenerates_the_schedule_reflects_it(
    client: TestClient, engine: Engine
) -> None:
    # Arrange: the worker is only available for Monday lunch, where they prefer to work.
    worker = _workers_of(engine, LUNCH_BAR)[0]
    lunch = _shift_ids(engine, LUNCH_BAR)[0]
    worker_headers = _auth(client, worker.name)
    _put(client, worker_headers, [{"weekday": "monday", "shift_id": lunch, "status": "preferred"}])
    assert _generate(client, _manager_of(LUNCH_BAR)).status_code == 201

    # Act
    mine = client.get(f"/me/schedule/{WEEK.isoformat()}", headers=worker_headers)

    # Assert
    assert [(a["weekday"], a["shift_id"]) for a in mine.json()["assignments"]] == [("monday", lunch)]


def test_a_worker_with_no_availability_at_all_is_never_placed(client: TestClient, engine: Engine) -> None:
    # Arrange
    worker = _workers_of(engine, LUNCH_BAR)[0]
    worker_headers = _auth(client, worker.name)
    _put(client, worker_headers, [])
    assert _generate(client, _manager_of(LUNCH_BAR)).status_code == 201

    # Act
    mine = client.get(f"/me/schedule/{WEEK.isoformat()}", headers=worker_headers)

    # Assert
    assert mine.json()["assignments"] == []


def test_a_worker_reads_only_their_own_restaurants_shifts_and_never_another_workers_answers(
    client: TestClient, engine: Engine
) -> None:
    # Arrange: a worker at each restaurant; the bistro worker answers "preferred" everywhere.
    lunch_bar_worker = _workers_of(engine, LUNCH_BAR)[0]
    bistro_worker = _workers_of(engine, BISTRO)[0]
    bistro_shifts = _shift_ids(engine, BISTRO)
    everything = [
        {"weekday": day, "shift_id": shift, "status": "preferred"} for day in WEEKDAYS for shift in bistro_shifts
    ]
    assert _put(client, _auth(client, bistro_worker.name), everything).status_code == 200

    # Act
    body = _get(client, _auth(client, lunch_bar_worker.name)).json()

    # Assert
    assert {s["id"] for s in body["shifts"]}.isdisjoint(bistro_shifts)
    assert {s["shift_id"] for s in body["slots"]}.isdisjoint(bistro_shifts)
    stored = _stored_for(engine, lunch_bar_worker.staff_member_id or 0)
    assert _statuses(body) == {key: stored.get(key, Availability.unavailable).value for key in _statuses(body)}
