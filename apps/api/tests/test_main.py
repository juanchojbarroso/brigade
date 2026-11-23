import sqlite3
from pathlib import Path

import pytest
from fastapi import APIRouter, FastAPI
from fastapi.testclient import TestClient
from httpx import Response

from app.config import Settings
from app.main import create_app, operation_id


def _router_with_list_items() -> APIRouter:
    router = APIRouter()

    @router.get("/items")
    def list_items() -> list[str]:
        return []

    return router


def test_duplicate_operation_ids_fail_the_suite_so_the_ts_client_never_loses_a_method() -> None:
    # Relies on the targeted `filterwarnings` entry in pyproject.toml turning this warning into an error.
    # Arrange
    app = FastAPI(generate_unique_id_function=operation_id)
    app.include_router(_router_with_list_items(), prefix="/a")
    app.include_router(_router_with_list_items(), prefix="/b")

    # Act / Assert: the raise is the outcome under test
    with pytest.raises(UserWarning, match="Duplicate Operation ID list_items"):
        app.openapi()


def _preflight(monkeypatch: pytest.MonkeyPatch, origin: str) -> Response:
    # The deploy sets the allowed web origin through this env setting, never in code.
    monkeypatch.setenv("CORS_ORIGINS", '["https://a.test"]')
    app = create_app(Settings(_env_file=None))

    return TestClient(app).options("/health", headers={"Origin": origin, "Access-Control-Request-Method": "GET"})


def test_cors_preflight_from_the_origin_in_the_env_setting_is_allowed(monkeypatch: pytest.MonkeyPatch) -> None:
    # Act
    response = _preflight(monkeypatch, "https://a.test")

    # Assert
    assert response.headers["access-control-allow-origin"] == "https://a.test"


def test_cors_preflight_from_an_origin_not_in_the_env_setting_gets_no_allow_origin_header(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Act
    response = _preflight(monkeypatch, "https://evil.test")

    # Assert
    assert "access-control-allow-origin" not in response.headers


def test_an_app_built_with_its_own_database_url_seeds_into_it_and_serves_requests_from_it(tmp_path: Path) -> None:
    # Arrange
    database = tmp_path / "own.db"
    settings = Settings(demo_mode=True, database_url=f"sqlite:///{database}", _env_file=None)

    # Act
    with TestClient(create_app(settings)) as client:  # entering runs the startup seed into `own.db`
        token = client.get("/demo/users").json()["data"][0]["demo_token"]
        response = client.get("/me", headers={"Authorization": f"Bearer {token}"})

    # Assert
    assert response.status_code == 200
    with sqlite3.connect(database) as own_db:  # the token must come from own.db, not any other database
        rows = own_db.execute("SELECT name FROM user WHERE demo_token = ?", (token,)).fetchall()
    assert rows == [(response.json()["name"],)]
