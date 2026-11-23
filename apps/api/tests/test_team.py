import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.models import Restaurant, Role, Shift, StaffMember, User
from app.seed import SEED, SHIFTS, TEAMS

LUNCH_BAR, BISTRO = SEED[0][0], SEED[1][0]
MANAGER_ONLY_PATHS = ["/staff-members", "/staff-members/1", "/shifts"]


def _auth(client: TestClient, name: str) -> dict[str, str]:
    users = client.get("/demo/users").json()["data"]
    token = next(u["demo_token"] for u in users if u["name"] == name)
    return {"Authorization": f"Bearer {token}"}


def _manager_of(restaurant_name: str) -> str:
    return next(manager for name, manager, _ in SEED if name == restaurant_name)


def _worker_of(restaurant_name: str) -> str:
    return next(workers[0] for name, _, workers in SEED if name == restaurant_name)


def _restaurant_id(session: Session, restaurant_name: str) -> int:
    restaurant_id = session.exec(select(Restaurant.id).where(Restaurant.name == restaurant_name)).one()
    assert restaurant_id is not None
    return restaurant_id


def _staff_member_ids(engine: Engine, restaurant_name: str) -> list[int]:
    with Session(engine) as session:
        restaurant_id = _restaurant_id(session, restaurant_name)
        return [i for i in session.exec(select(StaffMember.id).where(StaffMember.restaurant_id == restaurant_id)) if i]


def test_a_manager_lists_their_staff_members_with_station_and_weekly_limit(client: TestClient) -> None:
    # Arrange
    headers = _auth(client, _manager_of(LUNCH_BAR))

    # Act
    response = client.get("/staff-members", headers=headers)

    # Assert
    assert response.status_code == 200
    body = response.json()
    assert body["count"] == len(body["data"]) == len(TEAMS[LUNCH_BAR])
    assert {(s["name"], s["station"], s["weekly_limit"]) for s in body["data"]} == set(TEAMS[LUNCH_BAR])
    assert all(set(s) == {"id", "name", "station", "weekly_limit"} for s in body["data"])


@pytest.mark.parametrize("restaurant_name", [LUNCH_BAR, BISTRO])
def test_the_staff_members_list_never_includes_another_restaurants_rows(
    client: TestClient, engine: Engine, restaurant_name: str
) -> None:
    # Arrange
    headers = _auth(client, _manager_of(restaurant_name))

    # Act
    response = client.get("/staff-members", headers=headers)

    # Assert
    assert {s["id"] for s in response.json()["data"]} == set(_staff_member_ids(engine, restaurant_name))


@pytest.mark.parametrize("restaurant_name", [LUNCH_BAR, BISTRO])
def test_a_manager_lists_only_their_restaurants_shifts(
    client: TestClient, engine: Engine, restaurant_name: str
) -> None:
    # Arrange
    headers = _auth(client, _manager_of(restaurant_name))
    with Session(engine) as session:
        restaurant_id = _restaurant_id(session, restaurant_name)
        own_ids = set(session.exec(select(Shift.id).where(Shift.restaurant_id == restaurant_id)))

    # Act
    response = client.get("/shifts", headers=headers)

    # Assert
    assert response.status_code == 200
    body = response.json()
    assert body["count"] == len(body["data"]) == len(SHIFTS)
    assert [(s["name"], s["start_hour"], s["end_hour"]) for s in body["data"]] == SHIFTS
    assert {s["id"] for s in body["data"]} == own_ids


def test_a_manager_gets_one_of_their_own_staff_members_by_id(client: TestClient, engine: Engine) -> None:
    # Arrange
    staff_member_id = _staff_member_ids(engine, LUNCH_BAR)[0]

    # Act
    response = client.get(f"/staff-members/{staff_member_id}", headers=_auth(client, _manager_of(LUNCH_BAR)))

    # Assert
    assert response.status_code == 200
    assert response.json()["id"] == staff_member_id


def test_another_restaurants_staff_member_by_id_is_404_not_403_so_ids_do_not_leak(
    client: TestClient, engine: Engine
) -> None:
    # Arrange
    bistro_staff_member_id = _staff_member_ids(engine, BISTRO)[0]

    # Act
    response = client.get(f"/staff-members/{bistro_staff_member_id}", headers=_auth(client, _manager_of(LUNCH_BAR)))

    # Assert
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_a_staff_member_id_that_does_not_exist_is_404(client: TestClient) -> None:
    # Act
    response = client.get("/staff-members/999999", headers=_auth(client, _manager_of(LUNCH_BAR)))

    # Assert
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


@pytest.mark.parametrize("staff_member_id", ["0", "99999999999999999999", "abc"])
def test_a_staff_member_id_outside_the_valid_range_is_422_not_a_server_error(
    client: TestClient, staff_member_id: str
) -> None:
    # Act
    response = client.get(f"/staff-members/{staff_member_id}", headers=_auth(client, _manager_of(LUNCH_BAR)))

    # Assert
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


@pytest.mark.parametrize("path", ["/staff-members", "/shifts"])
def test_a_restaurant_id_in_the_query_is_ignored_so_the_tenant_only_comes_from_the_token(
    client: TestClient, engine: Engine, path: str
) -> None:
    # Arrange
    headers = _auth(client, _manager_of(LUNCH_BAR))
    with Session(engine) as session:
        bistro_id = _restaurant_id(session, BISTRO)
    own = client.get(path, headers=headers).json()

    # Act
    response = client.get(path, headers=headers, params={"restaurant_id": bistro_id})

    # Assert
    assert response.json() == own


@pytest.mark.parametrize("path", MANAGER_ONLY_PATHS)
def test_a_worker_gets_403_on_manager_only_team_endpoints(client: TestClient, path: str) -> None:
    # Arrange
    headers = _auth(client, _worker_of(LUNCH_BAR))

    # Act
    response = client.get(path, headers=headers)

    # Assert
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "forbidden"


@pytest.mark.parametrize("path", MANAGER_ONLY_PATHS)
def test_team_endpoints_without_a_token_answer_401(client: TestClient, path: str) -> None:
    # Act
    response = client.get(path)

    # Assert
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthenticated"


def test_the_seed_links_every_worker_to_one_staff_member_of_their_own_restaurant_and_no_manager(
    engine: Engine,
) -> None:
    # Act
    with Session(engine) as session:
        rows = session.exec(select(User, StaffMember).join(StaffMember, isouter=True)).all()

    # Assert
    for user, staff_member in rows:
        if user.role == Role.manager:
            assert staff_member is None
        else:
            assert staff_member is not None
            assert (staff_member.name, staff_member.restaurant_id) == (user.name, user.restaurant_id)


def _link_user(engine: Engine, *, user_restaurant: str, staff_restaurant: str, role: Role) -> None:
    with Session(engine) as session:
        staff_member_id = _staff_member_ids(engine, staff_restaurant)[-1]  # the seed leaves the last ones unlinked
        session.add(
            User(
                name="New Worker",
                role=role,
                restaurant_id=_restaurant_id(session, user_restaurant),
                staff_member_id=staff_member_id,
                demo_token="new-worker-token",
            )
        )
        session.commit()


def test_linking_a_user_to_another_restaurants_staff_member_is_rejected_by_the_database(engine: Engine) -> None:
    # Act / Assert
    with pytest.raises(IntegrityError, match="FOREIGN KEY"):
        _link_user(engine, user_restaurant=LUNCH_BAR, staff_restaurant=BISTRO, role=Role.worker)


def test_linking_a_worker_to_a_staff_member_of_their_own_restaurant_is_accepted(engine: Engine) -> None:
    # Act
    _link_user(engine, user_restaurant=LUNCH_BAR, staff_restaurant=LUNCH_BAR, role=Role.worker)

    # Assert
    with Session(engine) as session:
        assert session.exec(select(User).where(User.name == "New Worker")).one().staff_member_id is not None


def test_a_manager_linked_to_a_staff_member_is_rejected_because_managers_have_no_link(engine: Engine) -> None:
    # Act / Assert
    with pytest.raises(IntegrityError, match="worker_has_staff_member"):
        _link_user(engine, user_restaurant=LUNCH_BAR, staff_restaurant=LUNCH_BAR, role=Role.manager)


def test_a_worker_without_a_staff_member_is_rejected(engine: Engine) -> None:
    # Arrange
    with Session(engine) as session:
        user = User(
            name="Unlinked",
            role=Role.worker,
            restaurant_id=_restaurant_id(session, LUNCH_BAR),
            demo_token="unlinked-token",
        )
        session.add(user)

        # Act / Assert
        with pytest.raises(IntegrityError, match="worker_has_staff_member"):
            session.commit()


@pytest.mark.parametrize(
    ("start_hour", "end_hour"), [(16, 11), (11, 25), (-1, 5)], ids=["ends before it starts", "past 24", "negative"]
)
def test_a_shift_with_impossible_hours_is_rejected_by_the_database(
    engine: Engine, start_hour: int, end_hour: int
) -> None:
    # Arrange
    with Session(engine) as session:
        session.add(
            Shift(name="x", start_hour=start_hour, end_hour=end_hour, restaurant_id=_restaurant_id(session, LUNCH_BAR))
        )

        # Act / Assert
        with pytest.raises(IntegrityError, match="shift_hours"):
            session.commit()
