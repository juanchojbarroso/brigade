"""GET /me/profile through the HTTP API: a worker sees only their own profile."""

from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlmodel import Session, select

from app.models import StaffMember
from app.seed import SEED

LUNCH_BAR, BISTRO = SEED[0][0], SEED[1][0]
LUIS = "Luis Gómez"  # kitchen, weekly limit 5, at the lunch bar
DIEGO = "Diego Romero"  # kitchen, weekly limit 5, at the bistro


def _auth(client: TestClient, name: str) -> dict[str, str]:
    users = client.get("/demo/users").json()["data"]
    token = next(u["demo_token"] for u in users if u["name"] == name)
    return {"Authorization": f"Bearer {token}"}


def test_a_worker_sees_their_name_restaurant_station_and_weekly_limit(client: TestClient, engine: Engine) -> None:
    # Arrange
    with Session(engine) as session:
        staff_member = session.exec(select(StaffMember).where(StaffMember.name == LUIS)).one()

    # Act
    response = client.get("/me/profile", headers=_auth(client, LUIS))

    # Assert
    assert response.status_code == 200
    assert response.json() == {
        "name": LUIS,
        "restaurant_name": LUNCH_BAR,
        "station": staff_member.station.value,
        "weekly_limit": staff_member.weekly_limit,
    }


def test_a_worker_never_gets_another_restaurants_profile(client: TestClient) -> None:
    # Act
    response = client.get("/me/profile", headers=_auth(client, DIEGO))

    # Assert
    assert response.json()["name"] == DIEGO
    assert response.json()["restaurant_name"] == BISTRO
    assert LUNCH_BAR not in response.text


def test_the_profile_needs_a_token(client: TestClient) -> None:
    # Act
    response = client.get("/me/profile")

    # Assert
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthenticated"


def test_a_manager_has_no_profile_because_they_are_not_a_staff_member(client: TestClient) -> None:
    # Arrange
    manager = SEED[0][1]

    # Act
    response = client.get("/me/profile", headers=_auth(client, manager))

    # Assert
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "forbidden"


def test_the_profile_does_not_leak_ids_or_tokens(client: TestClient) -> None:
    # Act
    body = client.get("/me/profile", headers=_auth(client, LUIS)).json()

    # Assert
    assert set(body) == {"name", "restaurant_name", "station", "weekly_limit"}
