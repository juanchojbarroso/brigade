"""POST /schedules and GET /schedules/{week_start} through the HTTP API: the manager's own restaurant only."""

import logging
from collections import Counter
from collections.abc import Callable
from datetime import date

import pytest
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy import Engine
from sqlmodel import Session, col, delete, select

from app.domain.availability import Availability
from app.domain.demand import Weekday
from app.domain.scheduling import AssignmentResult, SlotInput, SolverResult, StaffInput
from app.models import Restaurant, Role, Schedule, Shift, StaffAvailability, StaffMember, User
from app.routes.schedule import get_solver
from app.seed import SEED

LUNCH_BAR, BISTRO = SEED[0][0], SEED[1][0]
WEEK = date(2026, 7, 6)  # a Monday
NEXT_WEEK = date(2026, 7, 13)
TUESDAY = date(2026, 7, 7)
WEEK_DAY = Weekday.monday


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


def _generate(client: TestClient, headers: dict[str, str], week: date = WEEK) -> Response:
    return client.post("/schedules", json={"week_start": week.isoformat()}, headers=headers)


def _get(client: TestClient, headers: dict[str, str], week: date = WEEK) -> Response:
    return client.get(f"/schedules/{week.isoformat()}", headers=headers)


def _staff_ids(engine: Engine, restaurant_name: str) -> set[int]:
    with Session(engine) as session:
        restaurant_id = _restaurant_id(session, restaurant_name)
        return {i for i in session.exec(select(StaffMember.id).where(StaffMember.restaurant_id == restaurant_id)) if i}


def _shift_ids(engine: Engine, restaurant_name: str) -> set[int]:
    with Session(engine) as session:
        restaurant_id = _restaurant_id(session, restaurant_name)
        return {i for i in session.exec(select(Shift.id).where(Shift.restaurant_id == restaurant_id)) if i}


def _set_all_availability(engine: Engine, restaurant_name: str, status: Availability) -> None:
    with Session(engine) as session:
        restaurant_id = _restaurant_id(session, restaurant_name)
        for row in session.exec(select(StaffAvailability).where(StaffAvailability.restaurant_id == restaurant_id)):
            row.status = status
        session.commit()


def _delete_all_availability(engine: Engine, restaurant_name: str) -> None:
    with Session(engine) as session:
        restaurant_id = _restaurant_id(session, restaurant_name)
        session.exec(delete(StaffAvailability).where(col(StaffAvailability.restaurant_id) == restaurant_id))
        session.commit()


def _schedule_count(engine: Engine) -> int:
    with Session(engine) as session:
        return len(session.exec(select(Schedule)).all())


def _needs(client: TestClient, headers: dict[str, str]) -> dict[tuple[str, int, str], int]:
    data = client.get("/staffing-need", headers=headers).json()["data"]
    return {(n["weekday"], n["shift"]["id"], n["station"]): n["staffing_need"] for n in data}


@pytest.mark.parametrize("restaurant_name", [LUNCH_BAR, BISTRO])
def test_a_manager_generates_the_schedule_of_a_week_for_their_own_restaurant(
    client: TestClient, engine: Engine, restaurant_name: str
) -> None:
    # Arrange
    headers = _auth(client, _manager_of(restaurant_name))

    # Act
    response = _generate(client, headers)

    # Assert
    assert response.status_code == 201
    body = response.json()
    assert body["week_start"] == WEEK.isoformat()
    assert body["generated_at"]
    assert {s["id"] for s in body["shifts"]} == _shift_ids(engine, restaurant_name)
    assert body["assignments"]
    assert {a["staff_member"]["id"] for a in body["assignments"]} <= _staff_ids(engine, restaurant_name)
    assert {a["shift_id"] for a in body["assignments"]} <= _shift_ids(engine, restaurant_name)
    assert set(body) == {"week_start", "generated_at", "shifts", "assignments", "shortfalls"}
    assert all(set(a["staff_member"]) == {"id", "name", "station"} for a in body["assignments"])


@pytest.mark.parametrize("restaurant_name", [LUNCH_BAR, BISTRO])
def test_the_generated_schedule_follows_the_hard_rules_and_reports_every_uncovered_need(
    client: TestClient, engine: Engine, restaurant_name: str
) -> None:
    # Arrange
    headers = _auth(client, _manager_of(restaurant_name))
    needs = _needs(client, headers)
    with Session(engine) as session:
        restaurant_id = _restaurant_id(session, restaurant_name)
        limits = {
            s.id: s.weekly_limit
            for s in session.exec(select(StaffMember).where(StaffMember.restaurant_id == restaurant_id))
        }
        allowed = {
            (a.staff_member_id, a.weekday.value, a.shift_id)
            for a in session.exec(select(StaffAvailability).where(StaffAvailability.restaurant_id == restaurant_id))
            if a.status != Availability.unavailable
        }

    # Act
    body = _generate(client, headers).json()

    # Assert
    assignments = body["assignments"]
    per_staff = Counter(a["staff_member"]["id"] for a in assignments)
    per_staff_day = Counter((a["staff_member"]["id"], a["weekday"]) for a in assignments)
    per_slot = Counter((a["weekday"], a["shift_id"], a["staff_member"]["station"]) for a in assignments)
    assert all(count <= limits[staff_id] for staff_id, count in per_staff.items())
    assert all(count == 1 for count in per_staff_day.values())
    assert all((a["staff_member"]["id"], a["weekday"], a["shift_id"]) in allowed for a in assignments)
    assert all(per_slot[slot] <= need for slot, need in needs.items())
    missing = {(s["weekday"], s["shift_id"], s["station"]): s["missing"] for s in body["shortfalls"]}
    assert missing == {slot: need - per_slot[slot] for slot, need in needs.items() if need > per_slot[slot]}
    assert missing, "the demo seed should leave some need uncovered, so the shortfall is visible"


def test_a_manager_reads_the_schedule_of_a_week_after_generating_it(client: TestClient) -> None:
    # Arrange
    headers = _auth(client, _manager_of(LUNCH_BAR))
    generated = _generate(client, headers).json()

    # Act
    response = _get(client, headers)

    # Assert
    assert response.status_code == 200
    assert response.json() == generated


def test_reading_a_week_with_no_schedule_is_a_404_not_found(client: TestClient) -> None:
    # Arrange
    headers = _auth(client, _manager_of(LUNCH_BAR))

    # Act
    response = _get(client, headers)

    # Assert
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_generating_again_replaces_the_weeks_schedule_instead_of_adding_a_second_one(
    client: TestClient, engine: Engine
) -> None:
    # Arrange
    headers = _auth(client, _manager_of(LUNCH_BAR))
    assert _generate(client, headers).json()["assignments"]
    _set_all_availability(engine, LUNCH_BAR, Availability.unavailable)

    # Act
    response = _generate(client, headers)

    # Assert
    assert response.status_code == 201
    assert response.json()["assignments"] == []
    assert _get(client, headers).json() == response.json()
    assert _schedule_count(engine) == 1


def test_each_week_keeps_its_own_schedule(client: TestClient, engine: Engine) -> None:
    # Arrange
    headers = _auth(client, _manager_of(LUNCH_BAR))
    first = _generate(client, headers, WEEK).json()
    _set_all_availability(engine, LUNCH_BAR, Availability.unavailable)

    # Act
    second = _generate(client, headers, NEXT_WEEK).json()

    # Assert
    assert _get(client, headers, WEEK).json() == first
    assert _get(client, headers, NEXT_WEEK).json() == second
    assert second["assignments"] == []
    assert _schedule_count(engine) == 2


def test_missing_availability_means_unavailable_so_nobody_is_placed_and_every_need_is_a_shortfall(
    client: TestClient, engine: Engine
) -> None:
    # Arrange
    headers = _auth(client, _manager_of(LUNCH_BAR))
    needs = _needs(client, headers)
    _delete_all_availability(engine, LUNCH_BAR)

    # Act
    body = _generate(client, headers).json()

    # Assert
    assert body["assignments"] == []
    assert {(s["weekday"], s["shift_id"], s["station"]): s["missing"] for s in body["shortfalls"]} == needs


def test_a_manager_never_sees_the_schedule_of_another_restaurant(client: TestClient) -> None:
    # Arrange
    lunch_bar_headers = _auth(client, _manager_of(LUNCH_BAR))
    bistro_headers = _auth(client, _manager_of(BISTRO))
    _generate(client, lunch_bar_headers)

    # Act
    response = _get(client, bistro_headers)

    # Assert
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_each_restaurant_gets_a_schedule_with_only_its_own_staff_and_shifts(client: TestClient, engine: Engine) -> None:
    # Arrange
    lunch_bar_headers = _auth(client, _manager_of(LUNCH_BAR))
    bistro_headers = _auth(client, _manager_of(BISTRO))
    lunch_bar_first = _generate(client, lunch_bar_headers).json()

    # Act
    bistro = _generate(client, bistro_headers).json()

    # Assert
    assert {a["staff_member"]["id"] for a in bistro["assignments"]} <= _staff_ids(engine, BISTRO)
    assert {s["id"] for s in bistro["shifts"]} == _shift_ids(engine, BISTRO)
    assert _get(client, lunch_bar_headers).json() == lunch_bar_first
    assert _schedule_count(engine) == 2


def test_another_restaurants_availability_never_changes_the_schedule_of_this_one(
    client: TestClient, engine: Engine
) -> None:
    # Arrange
    headers = _auth(client, _manager_of(LUNCH_BAR))
    before = _generate(client, headers).json()["assignments"]
    _set_all_availability(engine, BISTRO, Availability.unavailable)

    # Act
    after = _generate(client, headers).json()["assignments"]

    # Assert
    assert after == before


@pytest.mark.parametrize("not_a_monday", [TUESDAY, date(2026, 7, 12)])
def test_a_week_must_start_on_a_monday_so_one_week_has_one_schedule(client: TestClient, not_a_monday: date) -> None:
    # Arrange
    headers = _auth(client, _manager_of(LUNCH_BAR))

    # Act
    generated = _generate(client, headers, not_a_monday)
    read = _get(client, headers, not_a_monday)

    # Assert
    assert generated.status_code == read.status_code == 422
    assert generated.json()["error"]["code"] == read.json()["error"]["code"] == "validation_error"


def test_a_restaurant_id_in_the_body_is_rejected_because_the_tenant_comes_from_the_token(
    client: TestClient, engine: Engine
) -> None:
    # Arrange
    headers = _auth(client, _manager_of(LUNCH_BAR))
    with Session(engine) as session:
        bistro_id = _restaurant_id(session, BISTRO)

    # Act
    response = client.post(
        "/schedules", json={"week_start": WEEK.isoformat(), "restaurant_id": bistro_id}, headers=headers
    )

    # Assert
    assert response.status_code == 422
    assert _schedule_count(engine) == 0


def test_a_worker_gets_403_forbidden_on_both_endpoints(client: TestClient, engine: Engine) -> None:
    # Arrange
    with Session(engine) as session:
        worker = session.exec(select(User).where(col(User.role) == Role.worker)).first()
        assert worker is not None
        headers = {"Authorization": f"Bearer {worker.demo_token}"}

    # Act
    generated = _generate(client, headers)
    read = _get(client, headers)

    # Assert
    assert generated.status_code == read.status_code == 403
    assert generated.json()["error"]["code"] == read.json()["error"]["code"] == "forbidden"
    assert _schedule_count(engine) == 0


def test_a_request_without_a_valid_token_gets_401_unauthenticated_on_both_endpoints(client: TestClient) -> None:
    # Arrange
    headers = {"Authorization": "Bearer nope"}

    # Act
    generated = _generate(client, headers)
    read = _get(client, headers)

    # Assert
    assert generated.status_code == read.status_code == 401
    assert generated.json()["error"]["code"] == read.json()["error"]["code"] == "unauthenticated"


def test_with_demo_mode_off_a_demo_token_is_not_accepted_so_the_schedule_routes_fail_closed(
    make_client: Callable[..., TestClient], client: TestClient
) -> None:
    # Arrange
    headers = _auth(client, _manager_of(LUNCH_BAR))
    closed = make_client(is_demo_mode=False)

    # Act
    generated = _generate(closed, headers)
    read = _get(closed, headers)

    # Assert
    assert generated.status_code == read.status_code == 401


def _foreign_solver(foreign: AssignmentResult) -> Callable[[list[StaffInput], list[SlotInput], dict], SolverResult]:
    def solve(staff: list[StaffInput], slots: list[SlotInput], availability: dict) -> SolverResult:
        return SolverResult(assignments=[foreign], shortfalls=[])

    return solve


def test_a_solver_output_with_another_restaurants_staff_member_is_a_500_logged_and_never_saved(
    client: TestClient, engine: Engine, caplog: pytest.LogCaptureFixture
) -> None:
    # Arrange
    headers = _auth(client, _manager_of(LUNCH_BAR))
    bistro_staff_id = min(_staff_ids(engine, BISTRO))
    lunch_shift_id = min(_shift_ids(engine, LUNCH_BAR))
    foreign = AssignmentResult(staff_member_id=bistro_staff_id, weekday=WEEK_DAY, shift_id=lunch_shift_id)
    client.app.dependency_overrides[get_solver] = lambda: _foreign_solver(foreign)  # type: ignore[attr-defined]

    # Act
    with caplog.at_level(logging.ERROR):
        response = _generate(client, headers)

    # Assert
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert _schedule_count(engine) == 0
    assert any("solver" in record.getMessage() for record in caplog.records)


def test_a_solver_output_with_another_restaurants_shift_is_a_500_and_keeps_the_existing_schedule(
    client: TestClient, engine: Engine
) -> None:
    # Arrange
    headers = _auth(client, _manager_of(LUNCH_BAR))
    existing = _generate(client, headers).json()
    own_staff_id = min(_staff_ids(engine, LUNCH_BAR))
    bistro_shift_id = min(_shift_ids(engine, BISTRO))
    foreign = AssignmentResult(staff_member_id=own_staff_id, weekday=WEEK_DAY, shift_id=bistro_shift_id)
    client.app.dependency_overrides[get_solver] = lambda: _foreign_solver(foreign)  # type: ignore[attr-defined]

    # Act
    response = _generate(client, headers)

    # Assert
    assert response.status_code == 500
    assert _schedule_count(engine) == 1
    del client.app.dependency_overrides[get_solver]  # type: ignore[attr-defined]
    assert _get(client, headers).json() == existing


def test_a_failure_while_saving_the_new_schedule_keeps_the_old_one_because_the_replacement_is_one_transaction(
    client: TestClient, engine: Engine
) -> None:
    # Arrange: the solver returns the same placement twice, which passes the tenant check but breaks a unique
    # constraint when saving, after the old schedule's rows were already deleted in the same transaction.
    headers = _auth(client, _manager_of(LUNCH_BAR))
    existing = _generate(client, headers).json()
    own_staff_id = min(_staff_ids(engine, LUNCH_BAR))
    own_shift_id = min(_shift_ids(engine, LUNCH_BAR))
    twice = AssignmentResult(staff_member_id=own_staff_id, weekday=WEEK_DAY, shift_id=own_shift_id)

    def solve_twice(staff: list[StaffInput], slots: list[SlotInput], availability: dict) -> SolverResult:
        return SolverResult(assignments=[twice, twice], shortfalls=[])

    app = client.app
    app.dependency_overrides[get_solver] = lambda: solve_twice  # type: ignore[attr-defined]
    failing_client = TestClient(app, raise_server_exceptions=False)  # a 500 answer, not a re-raised exception

    # Act
    response = _generate(failing_client, headers)

    # Assert
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    del app.dependency_overrides[get_solver]  # type: ignore[attr-defined]
    assert _get(client, headers).json() == existing
    assert _schedule_count(engine) == 1
