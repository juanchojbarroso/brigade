from collections.abc import Callable
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlmodel import Session, select

from app.config import Settings
from app.db import make_engine
from app.main import create_app
from app.models import User
from app.seed import SEED, seed


def _demo_users(client: TestClient) -> list[dict[str, str]]:
    return client.get("/demo/users").json()["data"]


def _token_of(client: TestClient, name: str) -> str:
    return next(u["demo_token"] for u in _demo_users(client) if u["name"] == name)


def test_demo_users_lists_every_seeded_user_with_only_what_the_switcher_needs(client: TestClient) -> None:
    # Act
    response = client.get("/demo/users")

    # Assert
    assert response.status_code == 200
    body = response.json()
    assert body["count"] == len(body["data"]) == sum(1 + len(workers) for _, _, workers in SEED)
    assert all(set(u) == {"name", "role", "restaurant_name", "demo_token"} for u in body["data"])
    assert {u["restaurant_name"] for u in body["data"]} == {name for name, _, _ in SEED}


def test_every_seeded_restaurant_has_one_manager_and_some_workers(client: TestClient) -> None:
    # Act
    users = _demo_users(client)

    # Assert
    for restaurant_name, _, _ in SEED:
        roles = [u["role"] for u in users if u["restaurant_name"] == restaurant_name]
        assert roles.count("manager") == 1
        assert roles.count("worker") >= 1


def test_each_seeded_user_gets_their_own_demo_token(client: TestClient) -> None:
    # Act
    tokens = [u["demo_token"] for u in _demo_users(client)]

    # Assert
    assert len(set(tokens)) == len(tokens)


def test_me_returns_the_callers_name_role_and_restaurant_but_no_token(client: TestClient) -> None:
    # Arrange
    token = _token_of(client, "Ana Ruiz")

    # Act
    response = client.get("/me", headers={"Authorization": f"Bearer {token}"})

    # Assert
    assert response.status_code == 200
    assert response.json() == {"name": "Ana Ruiz", "role": "manager", "restaurant_name": "Mercado Lunch Bar"}


@pytest.mark.parametrize("name", ["Ana Ruiz", "Diego Romero"])
def test_me_answers_with_the_callers_own_restaurant_so_switching_user_switches_tenant(
    client: TestClient, name: str
) -> None:
    # Arrange
    user = next(u for u in _demo_users(client) if u["name"] == name)

    # Act
    response = client.get("/me", headers={"Authorization": f"Bearer {user['demo_token']}"})

    # Assert
    assert response.json()["restaurant_name"] == user["restaurant_name"]


@pytest.mark.parametrize(
    "headers",
    [{}, {"Authorization": "Bearer not-a-demo-token"}, {"Authorization": "Basic dXNlcjpwYXNz"}],
    ids=["no token", "unknown token", "not a bearer token"],
)
def test_me_rejects_a_caller_without_a_valid_token_with_401(client: TestClient, headers: dict[str, str]) -> None:
    # Act
    response = client.get("/me", headers=headers)

    # Assert
    assert response.status_code == 401


def test_with_demo_mode_off_the_switcher_is_404_so_a_non_demo_deploy_issues_no_tokens(
    make_client: Callable[..., TestClient],
) -> None:
    # Arrange
    client = make_client(is_demo_mode=False)

    # Act
    response = client.get("/demo/users")

    # Assert
    assert response.status_code == 404
    assert "demo_token" not in response.text


def test_with_demo_mode_off_a_valid_demo_token_is_rejected_with_401_so_auth_fails_closed(
    make_client: Callable[..., TestClient],
) -> None:
    # Arrange
    token = _token_of(make_client(is_demo_mode=True), "Ana Ruiz")
    client = make_client(is_demo_mode=False)

    # Act
    response = client.get("/me", headers={"Authorization": f"Bearer {token}"})

    # Assert
    assert response.status_code == 401


def _demo_tokens(engine: Engine) -> set[str]:
    with Session(engine) as session:
        return set(session.exec(select(User.demo_token)))


def test_startup_in_demo_mode_rebuilds_the_seed_so_old_demo_tokens_stop_working(tmp_path: Path) -> None:
    # Arrange
    url = f"sqlite:///{tmp_path / 'brigade.db'}"
    engine = make_engine(url)
    seed(engine)
    old_tokens = _demo_tokens(engine)

    # Act
    with TestClient(create_app(Settings(demo_mode=True, database_url=url, _env_file=None))):
        pass  # entering the client runs the app's startup

    # Assert
    new_tokens = _demo_tokens(engine)
    assert len(new_tokens) == sum(1 + len(workers) for _, _, workers in SEED)
    assert not new_tokens & old_tokens


def test_startup_with_demo_mode_off_leaves_the_database_alone_so_it_never_wipes_real_data(tmp_path: Path) -> None:
    # Arrange
    url = f"sqlite:///{tmp_path / 'brigade.db'}"
    engine = make_engine(url)
    seed(engine)
    tokens = _demo_tokens(engine)

    # Act
    with TestClient(create_app(Settings(demo_mode=False, database_url=url, _env_file=None))):
        pass

    # Assert
    assert _demo_tokens(engine) == tokens
