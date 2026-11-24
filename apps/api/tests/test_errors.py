from collections.abc import Callable
from typing import Annotated

import pytest
from fastapi import APIRouter, HTTPException, Query
from fastapi.testclient import TestClient
from pydantic import BaseModel, ConfigDict

from app.config import Settings
from app.errors import Forbidden
from app.main import create_app

SECRET = "sk-very-secret-value"


class _ShiftIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str


def _probe_router() -> APIRouter:
    """Test-only routes: no endpoint answers 403, 422 or 500 yet, but every future one goes through these handlers."""
    router = APIRouter(prefix="/_probe")

    @router.get("/manager-only")
    def manager_only() -> None:
        raise Forbidden()

    @router.get("/items")
    def list_items(limit: Annotated[int, Query(ge=1, le=100)]) -> list[str]:
        return []

    @router.post("/shifts")
    def create_shift(shift: _ShiftIn) -> _ShiftIn:
        return shift

    @router.get("/framework-error/{status_code}")
    def framework_error(status_code: int) -> None:
        raise HTTPException(status_code, detail=f"free text that must not leak: {SECRET}")

    @router.get("/boom")
    def boom() -> None:
        raise RuntimeError(f"SELECT * FROM users WHERE demo_token = '{SECRET}'")

    return router


@pytest.fixture
def probe_client() -> TestClient:
    app = create_app(Settings(_env_file=None))
    app.include_router(_probe_router())
    # Return the 500 response instead of re-raising, as a real server would.
    return TestClient(app, raise_server_exceptions=False)


def test_a_401_is_the_error_envelope_with_unauthenticated_and_a_www_authenticate_header(client: TestClient) -> None:
    # Act
    response = client.get("/me", headers={"Authorization": "Bearer not-a-demo-token"})

    # Assert
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert response.json() == {"error": {"code": "unauthenticated", "message": "Not authenticated"}}


def test_a_404_from_the_switcher_with_demo_mode_off_is_the_error_envelope_with_not_found(
    make_client: Callable[..., TestClient],
) -> None:
    # Arrange
    client = make_client(is_demo_mode=False)

    # Act
    response = client.get("/demo/users")

    # Assert
    assert response.status_code == 404
    assert response.json() == {"error": {"code": "not_found", "message": "Not found"}}


def test_an_unknown_path_is_the_error_envelope_with_not_found(client: TestClient) -> None:
    # Act
    response = client.get("/no-such-route")

    # Assert
    assert response.status_code == 404
    assert response.json() == {"error": {"code": "not_found", "message": "Not found"}}


def test_a_wrong_method_is_the_error_envelope_with_method_not_allowed(client: TestClient) -> None:
    # Act
    response = client.post("/health")

    # Assert
    assert response.status_code == 405
    assert response.headers["allow"] == "GET"
    assert response.json() == {"error": {"code": "method_not_allowed", "message": "Method not allowed"}}


def test_a_403_is_the_error_envelope_with_forbidden(probe_client: TestClient) -> None:
    # Act
    response = probe_client.get("/_probe/manager-only")

    # Assert
    assert response.status_code == 403
    assert response.json() == {"error": {"code": "forbidden", "message": "Forbidden"}}


@pytest.mark.parametrize(
    ("status_code", "code", "message"),
    [(415, "bad_request", "Bad request"), (503, "internal_error", "Internal server error")],
)
def test_a_framework_status_without_its_own_code_keeps_its_status_and_falls_back_to_a_generic_code(
    probe_client: TestClient, status_code: int, code: str, message: str
) -> None:
    # Act
    response = probe_client.get(f"/_probe/framework-error/{status_code}")

    # Assert
    assert response.status_code == status_code
    assert response.json() == {"error": {"code": code, "message": message}}


def test_a_422_on_a_query_param_is_the_error_envelope_with_the_invalid_field_in_details(
    probe_client: TestClient,
) -> None:
    # Act
    response = probe_client.get("/_probe/items", params={"limit": 0})

    # Assert
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert error["message"] == "Request validation failed"
    assert [detail["field"] for detail in error["details"]] == ["query.limit"]
    assert all(set(detail) == {"field", "message"} for detail in error["details"])


def test_a_422_on_a_body_with_an_extra_field_names_it_without_echoing_the_input(probe_client: TestClient) -> None:
    # Act
    response = probe_client.post("/_probe/shifts", json={"name": "lunch", "restaurant_id": SECRET})

    # Assert
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert [detail["field"] for detail in error["details"]] == ["body.restaurant_id"]
    assert SECRET not in response.text


def test_openapi_exposes_the_closed_error_code_enum_so_the_clients_can_map_every_code() -> None:
    # Act
    schemas = create_app(Settings(_env_file=None)).openapi()["components"]["schemas"]

    # Assert
    assert schemas["ErrorCode"]["enum"] == [
        "unauthenticated",
        "forbidden",
        "not_found",
        "method_not_allowed",
        "validation_error",
        "conflict",
        "bad_request",
        "internal_error",
    ]
    assert "HTTPValidationError" not in schemas


def test_openapi_documents_every_operations_errors_as_the_envelope() -> None:
    # Arrange
    app = create_app(Settings(_env_file=None))
    app.include_router(_probe_router())  # has inputs, so FastAPI would add its own 422 schema

    # Act
    paths = app.openapi()["paths"]

    # Assert
    envelope = {"$ref": "#/components/schemas/ErrorResponse"}
    for path, operations in paths.items():
        for method, operation in operations.items():
            errors = {code: r for code, r in operation["responses"].items() if not code.startswith("2")}
            assert "default" in errors, f"{method.upper()} {path}"
            for response in errors.values():
                assert response["content"]["application/json"]["schema"] == envelope, f"{method.upper()} {path}"


def test_an_unhandled_error_is_a_500_envelope_that_reveals_nothing_internal(probe_client: TestClient) -> None:
    # Act
    response = probe_client.get("/_probe/boom")

    # Assert
    assert response.status_code == 500
    assert response.json() == {"error": {"code": "internal_error", "message": "Internal server error"}}
