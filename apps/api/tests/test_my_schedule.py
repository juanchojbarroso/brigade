"""GET /me/schedule/{week_start} through the HTTP API: a worker sees only their own assignments."""

from collections.abc import Callable
from datetime import date

from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlmodel import Session, select

from app.domain.demand import Weekday
from app.domain.scheduling import AssignmentResult, SlotInput, SolverResult, StaffInput
from app.models import Restaurant, User
from app.routes.schedule import get_solver
from app.seed import SEED

LUNCH_BAR, BISTRO = SEED[0][0], SEED[1][0]
WEEK = date(2026, 7, 6)  # a Monday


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


def _shift_ids(client: TestClient, headers: dict[str, str]) -> list[int]:
    return sorted(s["id"] for s in client.get("/shifts", headers=headers).json()["data"])


def _fixed_solver(
    assignments: list[AssignmentResult],
) -> Callable[[list[StaffInput], list[SlotInput], dict], SolverResult]:
    def solve(staff: list[StaffInput], slots: list[SlotInput], availability: dict) -> SolverResult:
        return SolverResult(assignments=assignments, shortfalls=[])

    return solve


def _generate_with(client: TestClient, manager: str, assignments: list[AssignmentResult]) -> None:
    client.app.dependency_overrides[get_solver] = lambda: _fixed_solver(assignments)  # type: ignore[attr-defined]
    response = client.post("/schedules", json={"week_start": WEEK.isoformat()}, headers=_auth(client, manager))
    assert response.status_code == 201


def _mine(client: TestClient, headers: dict[str, str], week: date = WEEK):
    return client.get(f"/me/schedule/{week.isoformat()}", headers=headers)


def test_a_worker_sees_only_their_own_assignments_of_the_week(client: TestClient, engine: Engine) -> None:
    # Arrange: the manager's schedule places worker 1 on Monday and Tuesday and worker 2 on Monday.
    first, second = _workers_of(engine, LUNCH_BAR)[:2]
    manager = _manager_of(LUNCH_BAR)
    lunch, dinner = _shift_ids(client, _auth(client, manager))[:2]
    assert first.staff_member_id and second.staff_member_id
    _generate_with(
        client,
        manager,
        [
            AssignmentResult(first.staff_member_id, Weekday.monday, lunch),
            AssignmentResult(second.staff_member_id, Weekday.monday, lunch),
            AssignmentResult(first.staff_member_id, Weekday.tuesday, dinner),
        ],
    )

    # Act
    response = _mine(client, _auth(client, first.name))

    # Assert
    assert response.status_code == 200
    body = response.json()
    assert body["week_start"] == WEEK.isoformat()
    assert [(a["weekday"], a["shift_id"]) for a in body["assignments"]] == [
        ("monday", lunch),
        ("tuesday", dinner),
    ]
    assert {s["id"] for s in body["shifts"]} == {lunch, dinner}


def test_the_response_has_no_other_staff_members_data(client: TestClient, engine: Engine) -> None:
    # Arrange
    first, second = _workers_of(engine, LUNCH_BAR)[:2]
    manager = _manager_of(LUNCH_BAR)
    lunch = _shift_ids(client, _auth(client, manager))[0]
    assert first.staff_member_id and second.staff_member_id
    _generate_with(
        client,
        manager,
        [
            AssignmentResult(first.staff_member_id, Weekday.monday, lunch),
            AssignmentResult(second.staff_member_id, Weekday.monday, lunch),
        ],
    )

    # Act
    body = _mine(client, _auth(client, first.name)).json()

    # Assert
    assert set(body) == {"week_start", "generated_at", "shifts", "assignments"}
    assert all(set(a) == {"weekday", "shift_id", "station"} for a in body["assignments"])
    assert second.name not in str(body)


def test_a_worker_with_no_shift_that_week_gets_an_empty_list_not_a_404(client: TestClient, engine: Engine) -> None:
    # Arrange
    worker = _workers_of(engine, LUNCH_BAR)[0]
    _generate_with(client, _manager_of(LUNCH_BAR), [])

    # Act
    response = _mine(client, _auth(client, worker.name))

    # Assert
    assert response.status_code == 200
    assert response.json()["assignments"] == []


def test_a_week_with_no_schedule_is_a_404_not_found(client: TestClient, engine: Engine) -> None:
    # Arrange
    worker = _workers_of(engine, LUNCH_BAR)[0]

    # Act
    response = _mine(client, _auth(client, worker.name))

    # Assert
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_after_the_manager_generates_again_the_worker_sees_the_new_schedule(client: TestClient, engine: Engine) -> None:
    # Arrange
    worker = _workers_of(engine, LUNCH_BAR)[0]
    manager = _manager_of(LUNCH_BAR)
    lunch = _shift_ids(client, _auth(client, manager))[0]
    assert worker.staff_member_id
    _generate_with(client, manager, [])
    assert _mine(client, _auth(client, worker.name)).json()["assignments"] == []
    _generate_with(client, manager, [AssignmentResult(worker.staff_member_id, Weekday.friday, lunch)])

    # Act
    body = _mine(client, _auth(client, worker.name)).json()

    # Assert
    assert [(a["weekday"], a["shift_id"]) for a in body["assignments"]] == [("friday", lunch)]


def test_a_worker_never_sees_another_restaurants_schedule(client: TestClient, engine: Engine) -> None:
    # Arrange: only the lunch bar generated a week; a bistro worker asks for it.
    bistro_worker = _workers_of(engine, BISTRO)[0]
    _generate_with(client, _manager_of(LUNCH_BAR), [])

    # Act
    response = _mine(client, _auth(client, bistro_worker.name))

    # Assert
    assert response.status_code == 404


def test_a_manager_gets_403_forbidden(client: TestClient) -> None:
    # Act
    response = _mine(client, _auth(client, _manager_of(LUNCH_BAR)))

    # Assert
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "forbidden"


def test_a_request_without_a_valid_token_gets_401_unauthenticated(client: TestClient) -> None:
    # Act
    response = _mine(client, {"Authorization": "Bearer nope"})

    # Assert
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthenticated"


def test_a_week_must_start_on_a_monday(client: TestClient, engine: Engine) -> None:
    # Arrange
    worker = _workers_of(engine, LUNCH_BAR)[0]

    # Act
    response = _mine(client, _auth(client, worker.name), week=date(2026, 7, 7))

    # Assert
    assert response.status_code == 422
